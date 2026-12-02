from contextlib import asynccontextmanager
from datetime import datetime, timezone
import logging
import os

from bson import ObjectId
from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
import psycopg
from pymongo.errors import DuplicateKeyError

from .assessment import get_public_assessment, grade_assessment
from .auth import (
    create_access_token,
    get_current_user,
    hash_password,
    validate_auth_settings,
    verify_password,
)
from .db import (
    audit_logs,
    contexts,
    endorsements,
    messages,
    mongo,
    notifications,
    pg_conn,
    profiles,
    role_assessments,
    setup_mongo_collections,
)
from .matching import hybrid_match, recommend_roles_for_user
from .models import (
    ApplicationRequest,
    ApplicationStatusUpdate,
    AuthResponse,
    EndorsementCreate,
    LoginRequest,
    MatchRequest,
    MessageCreate,
    MilestoneCreate,
    MilestoneUpdate,
    ProfileUpdate,
    ProjectContextCreate,
    ProjectRoleCreate,
    RegisterRequest,
    UserSummary,
)
from .mongo_services import (
    count_unread_messages,
    create_notification,
    get_embedding_coverage,
    get_endorsement_summary,
    get_profile_completeness_distribution,
    get_skill_distribution,
    make_thread_id,
    record_profile_audit,
    search_profiles_text,
    serialize_doc,
)
from .semantic import cosine, embed

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    validate_auth_settings()
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS password_hash TEXT")
            cur.execute(
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS profile_visible BOOLEAN "
                "NOT NULL DEFAULT FALSE"
            )
            cur.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_users_visible
                ON users(profile_visible)
                WHERE profile_visible = TRUE
                """
            )
    setup_mongo_collections()
    yield
    mongo.close()


app = FastAPI(
    title="SkillSync API",
    description="Authenticated project and teammate discovery.",
    version="3.0.0",
    lifespan=lifespan,
)

frontend_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[frontend_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["Authorization", "Content-Type"],
)


def _auth_response(user: UserSummary) -> AuthResponse:
    return AuthResponse(access_token=create_access_token(user.user_id), user=user)


@app.get("/health")
def health() -> dict[str, str]:
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT version()")
            version = cur.fetchone()["version"]
    return {"status": "ok", "postgres": version.split(",")[0]}


@app.post(
    "/auth/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(req: RegisterRequest) -> AuthResponse:
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users (full_name, email, password_hash)
                VALUES (%s, %s, %s)
                ON CONFLICT (email) DO NOTHING
                RETURNING user_id, full_name, email, availability_hours, experience_years
                """,
                (req.full_name.strip(), req.email, hash_password(req.password)),
            )
            user = cur.fetchone()
        conn.commit()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    profiles.insert_one(
        {
            "user_id": user["user_id"],
            "bio": "",
            "resume_text": "",
            "projects": [],
            "skills_text": [],
        }
    )
    return _auth_response(UserSummary(**user))


@app.post("/auth/login", response_model=AuthResponse)
def login(req: LoginRequest) -> AuthResponse:
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT user_id, full_name, email, availability_hours,
                       experience_years, password_hash
                FROM users
                WHERE email = %s
                """,
                (req.email,),
            )
            user = cur.fetchone()

    if user is None or not verify_password(req.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email or password is incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _auth_response(UserSummary(**user))


@app.get("/auth/me", response_model=UserSummary)
def read_current_user(
    current_user: UserSummary = Depends(get_current_user),
) -> UserSummary:
    return current_user


@app.get("/roles")
def roles(search: str | None = Query(default=None, max_length=120)) -> list[dict]:
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT r.role_id, r.title, r.role_type, r.slots_total,
                       r.slots_filled, r.min_experience, r.status,
                       p.project_id, p.name AS project_name, p.project_type,
                       p.owner_id,
                       COALESCE(
                           array_agg(DISTINCT s.canonical_name)
                               FILTER (WHERE s.skill_id IS NOT NULL),
                           ARRAY[]::text[]
                       ) AS skills
                FROM project_roles r
                JOIN projects p ON p.project_id = r.project_id
                LEFT JOIN role_skills rs ON rs.role_id = r.role_id
                LEFT JOIN skills s ON s.skill_id = rs.skill_id
                WHERE r.status = 'open' AND p.status = 'open'
                GROUP BY r.role_id, p.project_id
                ORDER BY r.created_at DESC, r.role_id
                """
            )
            all_roles = cur.fetchall()

    query_text = (search or "").strip()
    if not query_text or not all_roles:
        return all_roles

    project_ids = list({r["project_id"] for r in all_roles})
    ctx_map = {
        c["project_id"]: c
        for c in contexts.find(
            {"project_id": {"$in": project_ids}},
            {"_id": 0, "project_id": 1, "description": 1, "required_technologies": 1},
        )
    }

    role_docs = []
    for r in all_roles:
        ctx = ctx_map.get(r["project_id"], {})
        extra_tech = " ".join(ctx.get("required_technologies", []))
        desc = ctx.get("description", "")
        role_docs.append(
            f"{r['title']} {r['role_type']} {r['project_name']} {r['project_type']} "
            f"{' '.join(r.get('skills', []))} {extra_tech} {desc}".strip()
        )

    vectors = embed([query_text, *role_docs])
    query_vec = vectors[0]
    tokens = [tok for tok in query_text.lower().split() if len(tok) >= 2]

    scored_roles = []
    for r, doc_text, role_vec in zip(all_roles, role_docs, vectors[1:]):
        sem_score = max(0.0, float(cosine(query_vec, role_vec)))
        doc_lower = doc_text.lower()
        hits = sum(1 for tok in tokens if tok in doc_lower)
        token_ratio = hits / max(1, len(tokens))
        combined = (0.80 * sem_score) + (0.20 * token_ratio)
        scored_roles.append((combined, sem_score, hits, r))

    matched = [
        {**r, "search_score": round(min(1.0, combined), 3)}
        for combined, sem_score, hits, r in scored_roles
        if hits > 0 or sem_score >= 0.42
    ]
    if not matched:
        matched = [
            {**r, "search_score": round(min(1.0, combined), 3)}
            for combined, sem_score, _, r in sorted(scored_roles, key=lambda x: x[0], reverse=True)
            if sem_score >= 0.30
        ][:6]

    matched.sort(key=lambda item: (-item["search_score"], item["role_id"]))
    return matched


@app.get("/roles/{role_id}/assessment")
def get_role_assessment(
    role_id: int,
    _: UserSummary = Depends(get_current_user),
) -> dict:
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT r.role_id, r.title, r.role_type,
                       COALESCE(
                           array_agg(DISTINCT s.canonical_name)
                               FILTER (WHERE s.skill_id IS NOT NULL),
                           ARRAY[]::text[]
                       ) AS skills
                FROM project_roles r
                LEFT JOIN role_skills rs ON rs.role_id = r.role_id
                LEFT JOIN skills s ON s.skill_id = rs.skill_id
                WHERE r.role_id = %s
                GROUP BY r.role_id
                """,
                (role_id,),
            )
            role = cur.fetchone()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")

    questions = get_public_assessment(
        role["role_id"],
        role["title"],
        role["role_type"],
        role.get("skills", []),
    )
    return {
        "role_id": role["role_id"],
        "title": role["title"],
        "questions": questions,
    }


@app.post("/roles", status_code=status.HTTP_201_CREATED)
def create_role(
    req: ProjectRoleCreate,
    current_user: UserSummary = Depends(get_current_user),
) -> dict[str, int | str]:
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO projects (owner_id, name, project_type)
                VALUES (%s, %s, %s)
                RETURNING project_id
                """,
                (current_user.user_id, req.project_name, req.project_type),
            )
            project_id = cur.fetchone()["project_id"]
            cur.execute(
                """
                INSERT INTO project_roles (
                    project_id, title, role_type, slots_total, min_experience
                )
                VALUES (%s, %s, %s, %s, %s)
                RETURNING role_id
                """,
                (
                    project_id,
                    req.title,
                    req.role_type,
                    req.slots_total,
                    req.min_experience,
                ),
            )
            role_id = cur.fetchone()["role_id"]

            for skill in req.skills:
                cur.execute(
                    """
                    INSERT INTO skills (canonical_name, category)
                    VALUES (%s, %s)
                    ON CONFLICT (canonical_name) DO NOTHING
                    """,
                    (skill, req.role_type),
                )
                cur.execute(
                    "SELECT skill_id FROM skills WHERE canonical_name = %s",
                    (skill,),
                )
                skill_id = cur.fetchone()["skill_id"]
                cur.execute(
                    """
                    INSERT INTO role_skills (role_id, skill_id, importance)
                    VALUES (%s, %s, 3)
                    """,
                    (role_id, skill_id),
                )
        conn.commit()
    return {"status": "created", "project_id": project_id, "role_id": role_id}


@app.post("/match")
def match(
    req: MatchRequest,
    current_user: UserSummary = Depends(get_current_user),
) -> dict:
    try:
        result = hybrid_match(
            req.role_id,
            req.top_k,
            req.candidate_pool,
            req.rerank,
            excluded_user_id=current_user.user_id,
        )
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error

    for candidate in result["matches"]:
        candidate.pop("text", None)
    return result


@app.get("/profiles/me")
def read_profile(
    current_user: UserSummary = Depends(get_current_user),
) -> dict:
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT profile_visible FROM users WHERE user_id = %s",
                (current_user.user_id,),
            )
            visibility = cur.fetchone()["profile_visible"]

    profile = profiles.find_one(
        {"user_id": current_user.user_id},
        {"_id": False, "embedding": False},
    ) or {}
    return {
        **profile,
        "user": current_user.model_dump(),
        "profile_visible": visibility,
        "skills": profile.get("skills_text", []),
    }


@app.put("/profiles/me")
def update_profile(
    req: ProfileUpdate,
    current_user: UserSummary = Depends(get_current_user),
) -> dict[str, str]:
    profile_text = " ".join(
        [req.bio, req.resume_text, " ".join(req.projects), " ".join(req.skills)]
    ).strip()
    vector = embed(profile_text)[0].tolist()
    normalized_skills = list(dict.fromkeys(skill.strip() for skill in req.skills))

    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET full_name = COALESCE(%s, full_name),
                    availability_hours = %s,
                    experience_years = %s,
                    profile_visible = %s
                WHERE user_id = %s
                """,
                (
                    req.full_name,
                    req.availability_hours,
                    req.experience_years,
                    req.profile_visible,
                    current_user.user_id,
                ),
            )
            cur.execute("DELETE FROM user_skills WHERE user_id = %s", (current_user.user_id,))
            skill_ids: list[int] = []
            for skill in normalized_skills:
                cur.execute(
                    """
                    INSERT INTO skills (canonical_name, category)
                    VALUES (%s, 'other')
                    ON CONFLICT (canonical_name) DO NOTHING
                    """,
                    (skill,),
                )
                cur.execute(
                    "SELECT skill_id FROM skills WHERE canonical_name = %s",
                    (skill,),
                )
                skill_ids.append(cur.fetchone()["skill_id"])
            if skill_ids:
                cur.executemany(
                    """
                    INSERT INTO user_skills (user_id, skill_id, proficiency, years_used)
                    VALUES (%s, %s, 3, 0)
                    """,
                    [(current_user.user_id, skill_id) for skill_id in skill_ids],
                )
        conn.commit()

    previous = profiles.find_one({"user_id": current_user.user_id}, {"_id": 0}) or {}
    changed_fields = []
    if previous.get("bio", "") != req.bio:
        changed_fields.append("bio")
    if previous.get("resume_text", "") != req.resume_text:
        changed_fields.append("resume_text")
    if previous.get("projects", []) != req.projects:
        changed_fields.append("projects")
    if previous.get("skills_text", []) != normalized_skills:
        changed_fields.append("skills_text")
    changed_fields.append("embedding")

    profiles.update_one(
        {"user_id": current_user.user_id},
        {
            "$set": {
                "user_id": current_user.user_id,
                "bio": req.bio,
                "resume_text": req.resume_text,
                "projects": req.projects,
                "skills_text": normalized_skills,
                "embedding": vector,
                "updated_at": datetime.now(timezone.utc),
            }
        },
        upsert=True,
    )
    record_profile_audit(
        user_id=current_user.user_id,
        action="profile_updated",
        changed_fields=changed_fields,
        snapshot={
            "bio": req.bio,
            "resume_text": req.resume_text[:500],
            "projects": req.projects,
            "skills_text": normalized_skills,
        },
    )
    return {"status": "updated"}


@app.post("/applications", status_code=status.HTTP_201_CREATED)
def apply(
    req: ApplicationRequest,
    current_user: UserSummary = Depends(get_current_user),
) -> dict:
    try:
        with pg_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT r.role_id, r.title, r.role_type, r.status, r.slots_filled, r.slots_total,
                           p.name AS project_name, p.owner_id,
                           COALESCE(
                               array_agg(DISTINCT s.canonical_name)
                                   FILTER (WHERE s.skill_id IS NOT NULL),
                               ARRAY[]::text[]
                           ) AS skills
                    FROM project_roles r
                    JOIN projects p ON p.project_id = r.project_id
                    LEFT JOIN role_skills rs ON rs.role_id = r.role_id
                    LEFT JOIN skills s ON s.skill_id = rs.skill_id
                    WHERE r.role_id = %s
                    GROUP BY r.role_id, p.project_id
                    """,
                    (req.role_id,),
                )
                role_meta = cur.fetchone()
                if not role_meta:
                    raise HTTPException(status_code=404, detail="Role not found.")
                if role_meta["owner_id"] == current_user.user_id:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="You cannot apply to a role you posted yourself.",
                    )

                # Lock the role row atomically (mirrors apply_to_role with FOR UPDATE)
                cur.execute(
                    "SELECT * FROM project_roles WHERE role_id = %s FOR UPDATE",
                    (req.role_id,),
                )
                locked_role = cur.fetchone()
                if not locked_role:
                    raise HTTPException(status_code=404, detail="Role not found.")
                if locked_role["status"] != "open" or locked_role["slots_filled"] >= locked_role["slots_total"]:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="This role has no remaining open slots.",
                    )

                cur.execute(
                    """
                    SELECT 1 FROM applications
                    WHERE user_id = %s AND role_id = %s AND status IN ('pending', 'accepted')
                    """,
                    (current_user.user_id, req.role_id),
                )
                if cur.fetchone():
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="You have already applied to this role.",
                    )

                cur.execute(
                    """
                    INSERT INTO applications (user_id, role_id, status)
                    VALUES (%s, %s, 'pending')
                    ON CONFLICT (user_id, role_id) DO UPDATE
                    SET status = 'pending', applied_at = now()
                    RETURNING application_id, user_id, role_id, status, applied_at
                    """,
                    (current_user.user_id, req.role_id),
                )
                application = cur.fetchone()
                cur.execute(
                    "UPDATE project_roles SET slots_filled = slots_filled + 1 WHERE role_id = %s",
                    (req.role_id,),
                )
            conn.commit()

        assessment_result = None
        if req.assessment_answers is not None and role_meta:
            assessment_result = grade_assessment(
                req.role_id,
                role_meta["title"],
                role_meta["role_type"],
                role_meta.get("skills", []),
                req.assessment_answers,
            )
            role_assessments.update_one(
                {"user_id": current_user.user_id, "role_id": req.role_id},
                {
                    "$set": {
                        "user_id": current_user.user_id,
                        "role_id": req.role_id,
                        "application_id": application["application_id"],
                        "answers": req.assessment_answers,
                        **assessment_result,
                        "submitted_at": datetime.now(timezone.utc),
                    }
                },
                upsert=True,
            )

        if role_meta and role_meta["owner_id"] != current_user.user_id:
            score_note = (
                f" (Knowledge check: {assessment_result['score']}/{assessment_result['total']})"
                if assessment_result
                else ""
            )
            create_notification(
                user_id=role_meta["owner_id"],
                notif_type="application_received",
                title=f"New application for {role_meta['title']}",
                body=f"{current_user.full_name} applied to {role_meta['title']} in {role_meta['project_name']}{score_note}.",
                data={
                    "role_id": req.role_id,
                    "application_id": application["application_id"],
                    "applicant_name": current_user.full_name,
                    "assessment": assessment_result,
                },
            )
        if role_meta:
            score_msg = (
                f" Knowledge check score: {assessment_result['score']}/{assessment_result['total']} ({assessment_result['percentage']}%)."
                if assessment_result
                else ""
            )
            create_notification(
                user_id=current_user.user_id,
                notif_type="application_submitted",
                title=f"Application submitted: {role_meta['title']}",
                body=f"You applied to {role_meta['title']} in {role_meta['project_name']}.{score_msg}",
                data={
                    "role_id": req.role_id,
                    "application_id": application["application_id"],
                    "assessment": assessment_result,
                },
            )
        return {
            "status": "success",
            "application": application,
            "assessment": assessment_result,
        }
    except HTTPException:
        raise
    except psycopg.Error as error:
        logger.exception("Application submission failed for user %s", current_user.user_id)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Application failed: {str(error).splitlines()[0]}",
        ) from error


@app.get("/applications")
def list_applications(
    current_user: UserSummary = Depends(get_current_user),
) -> list[dict]:
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT a.application_id, a.status, a.applied_at,
                       r.role_id, r.title AS role_title, r.role_type,
                       p.project_id, p.name AS project_name
                FROM applications a
                JOIN project_roles r ON r.role_id = a.role_id
                JOIN projects p ON p.project_id = r.project_id
                WHERE a.user_id = %s
                ORDER BY a.applied_at DESC
                """,
                (current_user.user_id,),
            )
            rows = cur.fetchall()
    for row in rows:
        assess = role_assessments.find_one(
            {"user_id": current_user.user_id, "role_id": row["role_id"]},
            {"_id": 0, "score": 1, "total": 1, "percentage": 1, "passed": 1},
        )
        row["assessment"] = assess
    return rows


@app.get("/analytics/project-summary")
def project_summary(
    _: UserSummary = Depends(get_current_user),
) -> list[dict]:
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT project_id, name, total_applications, accepted, pending, rejected
                FROM project_application_summary
                ORDER BY total_applications DESC
                """
            )
            return cur.fetchall()


# ---------------------------------------------------------------------------
# Phase 1: MongoDB Foundation Addons
# ---------------------------------------------------------------------------


@app.post("/projects/{project_id}/context")
def upsert_project_context(
    project_id: int,
    req: ProjectContextCreate,
    current_user: UserSummary = Depends(get_current_user),
) -> dict:
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT project_id, owner_id, name FROM projects WHERE project_id = %s",
                (project_id,),
            )
            project = cur.fetchone()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if project["owner_id"] != current_user.user_id:
        raise HTTPException(status_code=403, detail="Only the project owner can update context")

    ctx_text = " ".join(
        [
            project["name"],
            req.description,
            " ".join(req.required_technologies),
            req.tech_stack_notes,
            " ".join(req.project_goals),
            req.team_culture,
        ]
    ).strip()
    ctx_vec = embed(ctx_text)[0].tolist()
    now = datetime.now(timezone.utc)
    contexts.update_one(
        {"project_id": project_id},
        {
            "$set": {
                "project_id": project_id,
                "owner_id": current_user.user_id,
                "description": req.description,
                "required_technologies": req.required_technologies,
                "tech_stack_notes": req.tech_stack_notes,
                "project_goals": req.project_goals,
                "team_culture": req.team_culture,
                "context_embedding": ctx_vec,
                "updated_at": now,
            }
        },
        upsert=True,
    )
    return {"status": "updated", "project_id": project_id}


@app.get("/projects/{project_id}/context")
def get_project_context(
    project_id: int,
    _: UserSummary = Depends(get_current_user),
) -> dict:
    doc = contexts.find_one(
        {"project_id": project_id},
        {"_id": 0, "context_embedding": 0},
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Project context not found")
    return serialize_doc(doc) or {}


@app.get("/profiles/me/history")
def read_profile_history(
    current_user: UserSummary = Depends(get_current_user),
) -> list[dict]:
    docs = (
        audit_logs.find({"user_id": current_user.user_id})
        .sort("timestamp", -1)
        .limit(30)
    )
    return [d for d in (serialize_doc(doc) for doc in docs) if d is not None]


@app.get("/search/profiles")
def search_profiles(
    q: str = Query(min_length=1, max_length=120),
    _: UserSummary = Depends(get_current_user),
) -> list[dict]:
    query_str = q.strip()
    pattern = f"%{query_str}%"

    # 1. Name & structured match in PostgreSQL
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT user_id, full_name, availability_hours, experience_years
                FROM users
                WHERE profile_visible = TRUE AND full_name ILIKE %s
                ORDER BY experience_years DESC
                LIMIT 20
                """,
                (pattern,),
            )
            name_matches = cur.fetchall()

    # 2. Weighted $text search in MongoDB (skills_text, bio, resume_text)
    raw_hits = search_profiles_text(query_str, limit=30)
    text_hit_map = {hit["user_id"]: hit for hit in raw_hits}

    candidate_ids = list({u["user_id"] for u in name_matches} | set(text_hit_map.keys()))
    if not candidate_ids:
        return []

    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT user_id, full_name, availability_hours, experience_years
                FROM users
                WHERE user_id = ANY(%s) AND profile_visible = TRUE
                """,
                (candidate_ids,),
            )
            visible_users = {row["user_id"]: row for row in cur.fetchall()}

    # Fetch MongoDB docs for any name-matched users not in text_hit_map
    missing_mongo_ids = [uid for uid in visible_users if uid not in text_hit_map]
    if missing_mongo_ids:
        for doc in profiles.find(
            {"user_id": {"$in": missing_mongo_ids}},
            {"_id": 0, "user_id": 1, "bio": 1, "skills_text": 1, "projects": 1},
        ):
            text_hit_map[doc["user_id"]] = doc

    name_ids = {u["user_id"] for u in name_matches}
    results = []
    for uid, u in visible_users.items():
        hit = text_hit_map.get(uid, {})
        is_name_match = uid in name_ids
        text_score = float(hit.get("text_score", 0.0))
        relevance = (10.0 if is_name_match else 0.0) + text_score
        results.append(
            {
                "user_id": u["user_id"],
                "full_name": u["full_name"],
                "availability_hours": u["availability_hours"],
                "experience_years": float(u["experience_years"]),
                "bio": hit.get("bio", ""),
                "skills": hit.get("skills_text", []),
                "projects": hit.get("projects", []),
                "text_score": round(relevance, 3),
            }
        )

    results.sort(key=lambda item: item["text_score"], reverse=True)
    return results[:25]


@app.get("/analytics/skill-distribution")
def skill_distribution(_: UserSummary = Depends(get_current_user)) -> list[dict]:
    return get_skill_distribution(limit=20)


@app.get("/analytics/profile-completeness")
def profile_completeness_stats(_: UserSummary = Depends(get_current_user)) -> list[dict]:
    return get_profile_completeness_distribution()


@app.get("/analytics/embedding-coverage")
def embedding_coverage_stats(_: UserSummary = Depends(get_current_user)) -> dict:
    return get_embedding_coverage()


@app.get("/analytics/platform-insights")
def platform_insights(_: UserSummary = Depends(get_current_user)) -> dict:
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT LOWER(s.canonical_name) AS skill, COUNT(*)::int AS demand_count
                FROM role_skills rs
                JOIN skills s ON s.skill_id = rs.skill_id
                JOIN project_roles r ON r.role_id = rs.role_id
                WHERE r.status = 'open'
                GROUP BY LOWER(s.canonical_name)
                ORDER BY demand_count DESC, skill ASC
                LIMIT 20
                """
            )
            demand_rows = cur.fetchall()

            cur.execute(
                """
                SELECT
                    COUNT(*)::int AS total_applications,
                    COUNT(*) FILTER (WHERE status = 'pending')::int AS pending,
                    COUNT(*) FILTER (WHERE status = 'accepted')::int AS accepted,
                    COUNT(*) FILTER (WHERE status = 'rejected')::int AS rejected,
                    COUNT(*) FILTER (WHERE status = 'withdrawn')::int AS withdrawn
                FROM applications
                """
            )
            funnel = cur.fetchone()

    supply_list = get_skill_distribution(limit=30)
    supply_map = {item["skill"]: item["count"] for item in supply_list}
    supply_demand_gap = [
        {
            "skill": row["skill"],
            "demand": row["demand_count"],
            "supply": supply_map.get(row["skill"], 0),
        }
        for row in demand_rows
    ]

    return {
        "skill_supply": supply_list[:15],
        "skill_demand_gap": supply_demand_gap[:12],
        "profile_completeness": get_profile_completeness_distribution(),
        "embedding_coverage": get_embedding_coverage(),
        "application_funnel": funnel,
    }


@app.get("/notifications")
def list_notifications(
    current_user: UserSummary = Depends(get_current_user),
) -> list[dict]:
    docs = (
        notifications.find({"user_id": current_user.user_id})
        .sort("created_at", -1)
        .limit(30)
    )
    return [d for d in (serialize_doc(doc) for doc in docs) if d is not None]


@app.get("/notifications/unread-count")
def unread_notification_count(
    current_user: UserSummary = Depends(get_current_user),
) -> dict[str, int]:
    return {
        "unread_notifications": notifications.count_documents(
            {"user_id": current_user.user_id, "read": False}
        ),
        "unread_messages": count_unread_messages(current_user.user_id),
    }


@app.put("/notifications/read-all")
def mark_all_notifications_read(
    current_user: UserSummary = Depends(get_current_user),
) -> dict[str, int]:
    res = notifications.update_many(
        {"user_id": current_user.user_id, "read": False},
        {"$set": {"read": True}},
    )
    return {"updated": res.modified_count}


@app.put("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    current_user: UserSummary = Depends(get_current_user),
) -> dict[str, str]:
    try:
        oid = ObjectId(notification_id)
    except Exception as error:
        raise HTTPException(status_code=400, detail="Invalid notification ID") from error
    res = notifications.update_one(
        {"_id": oid, "user_id": current_user.user_id},
        {"$set": {"read": True}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"status": "read"}


# ---------------------------------------------------------------------------
# Phase 2 & 3: Platform Elevation Features
# ---------------------------------------------------------------------------


@app.get("/recommendations/roles")
def recommended_roles(
    top_k: int = Query(default=5, ge=1, le=20),
    current_user: UserSummary = Depends(get_current_user),
) -> list[dict]:
    return recommend_roles_for_user(current_user.user_id, top_k=top_k)


@app.get("/roles/{role_id}/skill-gap")
def role_skill_gap(
    role_id: int,
    current_user: UserSummary = Depends(get_current_user),
) -> dict:
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT s.canonical_name, rs.importance
                FROM role_skills rs
                JOIN skills s ON s.skill_id = rs.skill_id
                WHERE rs.role_id = %s
                ORDER BY rs.importance DESC, s.canonical_name
                """,
                (role_id,),
            )
            role_skills = cur.fetchall()
            if not role_skills:
                cur.execute("SELECT 1 FROM project_roles WHERE role_id = %s", (role_id,))
                if not cur.fetchone():
                    raise HTTPException(status_code=404, detail="Role not found")

            cur.execute(
                """
                SELECT s.canonical_name
                FROM user_skills us
                JOIN skills s ON s.skill_id = us.skill_id
                WHERE us.user_id = %s
                """,
                (current_user.user_id,),
            )
            user_skills = [row["canonical_name"] for row in cur.fetchall()]

    user_lower = {s.lower(): s for s in user_skills}
    req_lower = {r["canonical_name"].lower(): r["canonical_name"] for r in role_skills}

    matched = [req_lower[k] for k in req_lower if k in user_lower]
    missing = [req_lower[k] for k in req_lower if k not in user_lower]
    extra = [user_lower[k] for k in user_lower if k not in req_lower]
    pct = round((len(matched) / len(req_lower)) * 100) if req_lower else 100

    return {
        "role_id": role_id,
        "matched_skills": matched,
        "missing_skills": missing,
        "extra_skills": extra[:8],
        "match_percentage": pct,
    }


@app.get("/roles/mine")
def list_my_roles(
    current_user: UserSummary = Depends(get_current_user),
) -> list[dict]:
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT r.role_id, r.title, r.role_type, r.slots_total, r.slots_filled,
                       r.min_experience, r.status, r.created_at,
                       p.project_id, p.name AS project_name, p.project_type,
                       COUNT(a.application_id)::int AS total_applications,
                       COUNT(a.application_id) FILTER (WHERE a.status = 'pending')::int AS pending_applications,
                       COUNT(a.application_id) FILTER (WHERE a.status = 'accepted')::int AS accepted_applications
                FROM project_roles r
                JOIN projects p ON p.project_id = r.project_id
                LEFT JOIN applications a ON a.role_id = r.role_id
                WHERE p.owner_id = %s
                GROUP BY r.role_id, p.project_id
                ORDER BY r.created_at DESC, r.role_id DESC
                """,
                (current_user.user_id,),
            )
            return cur.fetchall()


@app.get("/roles/{role_id}/applications")
def list_role_applications(
    role_id: int,
    current_user: UserSummary = Depends(get_current_user),
) -> list[dict]:
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT p.owner_id, r.title
                FROM project_roles r
                JOIN projects p ON p.project_id = r.project_id
                WHERE r.role_id = %s
                """,
                (role_id,),
            )
            role = cur.fetchone()
            if not role:
                raise HTTPException(status_code=404, detail="Role not found")
            if role["owner_id"] != current_user.user_id:
                raise HTTPException(status_code=403, detail="Only the role owner can review applications")

            cur.execute(
                """
                SELECT a.application_id, a.status, a.applied_at,
                       u.user_id, u.full_name, u.experience_years, u.availability_hours,
                       COALESCE(
                           array_agg(DISTINCT s.canonical_name)
                               FILTER (WHERE s.skill_id IS NOT NULL),
                           ARRAY[]::text[]
                       ) AS skills
                FROM applications a
                JOIN users u ON u.user_id = a.user_id
                LEFT JOIN user_skills us ON us.user_id = u.user_id
                LEFT JOIN skills s ON s.skill_id = us.skill_id
                WHERE a.role_id = %s
                GROUP BY a.application_id, u.user_id
                ORDER BY a.applied_at DESC
                """,
                (role_id,),
            )
            rows = cur.fetchall()

    for row in rows:
        doc = profiles.find_one({"user_id": row["user_id"]}, {"_id": 0, "bio": 1})
        row["bio"] = doc.get("bio", "") if doc else ""
        row["endorsement_count"] = endorsements.count_documents({"endorsed_id": row["user_id"]})
        assess = role_assessments.find_one(
            {"user_id": row["user_id"], "role_id": role_id},
            {"_id": 0, "score": 1, "total": 1, "percentage": 1, "passed": 1},
        )
        row["assessment"] = assess
    return rows


@app.put("/applications/{application_id}/status")
def update_application_status(
    application_id: int,
    req: ApplicationStatusUpdate,
    current_user: UserSummary = Depends(get_current_user),
) -> dict:
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT a.application_id, a.user_id AS applicant_id, a.role_id, a.status AS current_status,
                       r.title AS role_title, r.slots_filled, r.slots_total,
                       p.project_id, p.name AS project_name, p.owner_id
                FROM applications a
                JOIN project_roles r ON r.role_id = a.role_id
                JOIN projects p ON p.project_id = r.project_id
                WHERE a.application_id = %s
                FOR UPDATE OF r
                """,
                (application_id,),
            )
            app_row = cur.fetchone()
            if not app_row:
                raise HTTPException(status_code=404, detail="Application not found")

            is_owner = app_row["owner_id"] == current_user.user_id
            is_applicant = app_row["applicant_id"] == current_user.user_id

            if req.status == "withdrawn":
                if not is_applicant:
                    raise HTTPException(status_code=403, detail="Only the applicant can withdraw")
            else:
                if not is_owner:
                    raise HTTPException(status_code=403, detail="Only the role owner can accept or reject")

            old_status = app_row["current_status"]
            if old_status == req.status:
                return {"status": req.status, "application_id": application_id}

            cur.execute(
                "UPDATE applications SET status = %s WHERE application_id = %s",
                (req.status, application_id),
            )

            # apply_to_role increments slots_filled on pending; release slot on reject/withdraw.
            if old_status in ("pending", "accepted") and req.status in ("rejected", "withdrawn"):
                cur.execute(
                    """
                    UPDATE project_roles
                    SET slots_filled = GREATEST(0, slots_filled - 1),
                        status = CASE
                            WHEN GREATEST(0, slots_filled - 1) < slots_total THEN 'open'
                            ELSE status
                        END
                    WHERE role_id = %s
                    """,
                    (app_row["role_id"],),
                )
            elif old_status in ("rejected", "withdrawn") and req.status == "accepted":
                if app_row["slots_filled"] >= app_row["slots_total"]:
                    raise HTTPException(status_code=409, detail="Role has no remaining open slots")
                cur.execute(
                    "UPDATE project_roles SET slots_filled = slots_filled + 1 WHERE role_id = %s",
                    (app_row["role_id"],),
                )
        conn.commit()

    if req.status in ("accepted", "rejected"):
        create_notification(
            user_id=app_row["applicant_id"],
            notif_type="status_updated",
            title=f"Application {req.status}: {app_row['role_title']}",
            body=f"Your application for {app_row['role_title']} in {app_row['project_name']} was {req.status}.",
            data={
                "role_id": app_row["role_id"],
                "project_id": app_row["project_id"],
                "application_id": application_id,
                "status": req.status,
            },
        )
    return {"status": req.status, "application_id": application_id}


@app.get("/projects/mine")
def list_my_projects(
    current_user: UserSummary = Depends(get_current_user),
) -> list[dict]:
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT DISTINCT p.project_id, p.name, p.project_type, p.status, p.owner_id,
                       (p.owner_id = %s) AS is_owner
                FROM projects p
                LEFT JOIN project_roles r ON r.project_id = p.project_id
                LEFT JOIN applications a ON a.role_id = r.role_id
                WHERE p.owner_id = %s
                   OR (a.user_id = %s AND a.status = 'accepted')
                ORDER BY p.project_id DESC
                """,
                (current_user.user_id, current_user.user_id, current_user.user_id),
            )
            return cur.fetchall()


@app.get("/projects/{project_id}/team")
def get_project_team(
    project_id: int,
    current_user: UserSummary = Depends(get_current_user),
) -> dict:
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT p.project_id, p.name, p.project_type, p.status, p.owner_id,
                       u.full_name AS owner_name
                FROM projects p
                JOIN users u ON u.user_id = p.owner_id
                WHERE p.project_id = %s
                """,
                (project_id,),
            )
            project = cur.fetchone()
            if not project:
                raise HTTPException(status_code=404, detail="Project not found")

            cur.execute(
                """
                SELECT u.user_id, u.full_name, u.experience_years, u.availability_hours,
                       r.title AS role_title, r.role_type,
                       COALESCE(
                           array_agg(DISTINCT s.canonical_name)
                               FILTER (WHERE s.skill_id IS NOT NULL),
                           ARRAY[]::text[]
                       ) AS skills
                FROM applications a
                JOIN project_roles r ON r.role_id = a.role_id
                JOIN users u ON u.user_id = a.user_id
                LEFT JOIN user_skills us ON us.user_id = u.user_id
                LEFT JOIN skills s ON s.skill_id = us.skill_id
                WHERE r.project_id = %s AND a.status = 'accepted'
                GROUP BY u.user_id, r.role_id
                ORDER BY u.full_name
                """,
                (project_id,),
            )
            members = cur.fetchall()

            cur.execute(
                """
                SELECT milestone_id, title, due_at, completed
                FROM milestones
                WHERE project_id = %s
                ORDER BY due_at ASC, milestone_id ASC
                """,
                (project_id,),
            )
            milestones = cur.fetchall()

    ctx = contexts.find_one({"project_id": project_id}, {"_id": 0, "context_embedding": 0})
    skill_coverage: dict[str, int] = {}
    for m in members:
        for sk in m.get("skills", []):
            skill_coverage[sk] = skill_coverage.get(sk, 0) + 1

    return {
        "project": project,
        "context": serialize_doc(ctx),
        "members": members,
        "skill_coverage": skill_coverage,
        "milestones": milestones,
        "is_owner": project["owner_id"] == current_user.user_id,
    }


@app.post("/projects/{project_id}/milestones", status_code=status.HTTP_201_CREATED)
def create_milestone(
    project_id: int,
    req: MilestoneCreate,
    current_user: UserSummary = Depends(get_current_user),
) -> dict:
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT owner_id FROM projects WHERE project_id = %s", (project_id,))
            project = cur.fetchone()
            if not project:
                raise HTTPException(status_code=404, detail="Project not found")
            if project["owner_id"] != current_user.user_id:
                raise HTTPException(status_code=403, detail="Only the project owner can add milestones")
            cur.execute(
                """
                INSERT INTO milestones (project_id, title, due_at)
                VALUES (%s, %s, %s::timestamptz)
                RETURNING milestone_id, project_id, title, due_at, completed
                """,
                (project_id, req.title, req.due_at),
            )
            row = cur.fetchone()
        conn.commit()
    return row


@app.put("/milestones/{milestone_id}")
def toggle_milestone(
    milestone_id: int,
    req: MilestoneUpdate,
    current_user: UserSummary = Depends(get_current_user),
) -> dict:
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT m.milestone_id, p.owner_id
                FROM milestones m
                JOIN projects p ON p.project_id = m.project_id
                WHERE m.milestone_id = %s
                """,
                (milestone_id,),
            )
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Milestone not found")
            if row["owner_id"] != current_user.user_id:
                raise HTTPException(status_code=403, detail="Only the project owner can update milestones")
            cur.execute(
                """
                UPDATE milestones SET completed = %s
                WHERE milestone_id = %s
                RETURNING milestone_id, project_id, title, due_at, completed
                """,
                (req.completed, milestone_id),
            )
            updated = cur.fetchone()
        conn.commit()
    return updated


@app.post("/messages", status_code=status.HTTP_201_CREATED)
def send_message(
    req: MessageCreate,
    current_user: UserSummary = Depends(get_current_user),
) -> dict:
    if req.recipient_id == current_user.user_id:
        raise HTTPException(status_code=400, detail="Cannot send a message to yourself")

    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT user_id, full_name FROM users WHERE user_id = %s", (req.recipient_id,))
            recipient = cur.fetchone()
    if not recipient:
        raise HTTPException(status_code=404, detail="Recipient user not found")

    thread_id = make_thread_id(current_user.user_id, req.recipient_id, req.role_id)
    now = datetime.now(timezone.utc)
    doc = {
        "thread_id": thread_id,
        "sender_id": current_user.user_id,
        "sender_name": current_user.full_name,
        "recipient_id": req.recipient_id,
        "recipient_name": recipient["full_name"],
        "role_id": req.role_id,
        "project_id": req.project_id,
        "body": req.body,
        "read": False,
        "created_at": now,
    }
    res = messages.insert_one(doc)
    doc["_id"] = res.inserted_id

    create_notification(
        user_id=req.recipient_id,
        notif_type="new_message",
        title=f"Message from {current_user.full_name}",
        body=req.body[:140],
        data={"thread_id": thread_id, "sender_id": current_user.user_id},
    )
    return serialize_doc(doc) or {}


@app.get("/messages/threads")
def list_message_threads(
    current_user: UserSummary = Depends(get_current_user),
) -> list[dict]:
    pipeline = [
        {
            "$match": {
                "$or": [
                    {"sender_id": current_user.user_id},
                    {"recipient_id": current_user.user_id},
                ]
            }
        },
        {"$sort": {"created_at": -1}},
        {
            "$group": {
                "_id": "$thread_id",
                "last_body": {"$first": "$body"},
                "last_at": {"$first": "$created_at"},
                "sender_id": {"$first": "$sender_id"},
                "sender_name": {"$first": "$sender_name"},
                "recipient_id": {"$first": "$recipient_id"},
                "recipient_name": {"$first": "$recipient_name"},
                "role_id": {"$first": "$role_id"},
                "unread_count": {
                    "$sum": {
                        "$cond": [
                            {
                                "$and": [
                                    {"$eq": ["$recipient_id", current_user.user_id]},
                                    {"$eq": ["$read", False]},
                                ]
                            },
                            1,
                            0,
                        ]
                    }
                },
            }
        },
        {"$sort": {"last_at": -1}},
    ]
    threads = []
    for row in messages.aggregate(pipeline):
        other_id = row["recipient_id"] if row["sender_id"] == current_user.user_id else row["sender_id"]
        other_name = row["recipient_name"] if row["sender_id"] == current_user.user_id else row["sender_name"]
        threads.append(
            {
                "thread_id": row["_id"],
                "other_user_id": other_id,
                "other_user_name": other_name or f"Member #{other_id}",
                "last_body": row["last_body"],
                "last_at": row["last_at"].isoformat() if isinstance(row["last_at"], datetime) else str(row["last_at"]),
                "role_id": row.get("role_id"),
                "unread_count": row["unread_count"],
            }
        )
    return threads


@app.get("/messages/thread/{thread_id}")
def get_message_thread(
    thread_id: str,
    current_user: UserSummary = Depends(get_current_user),
) -> list[dict]:
    docs = list(
        messages.find(
            {
                "thread_id": thread_id,
                "$or": [
                    {"sender_id": current_user.user_id},
                    {"recipient_id": current_user.user_id},
                ],
            }
        ).sort("created_at", 1)
    )
    messages.update_many(
        {"thread_id": thread_id, "recipient_id": current_user.user_id, "read": False},
        {"$set": {"read": True}},
    )
    return [d for d in (serialize_doc(doc) for doc in docs) if d is not None]


@app.post("/endorsements", status_code=status.HTTP_201_CREATED)
def create_endorsement(
    req: EndorsementCreate,
    current_user: UserSummary = Depends(get_current_user),
) -> dict:
    if req.endorsed_id == current_user.user_id:
        raise HTTPException(status_code=400, detail="Cannot endorse yourself")

    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT user_id FROM users WHERE user_id = %s", (req.endorsed_id,))
            if not cur.fetchone():
                raise HTTPException(status_code=404, detail="Endorsed user not found")
            cur.execute("SELECT name FROM projects WHERE project_id = %s", (req.project_id,))
            proj = cur.fetchone()
            if not proj:
                raise HTTPException(status_code=404, detail="Project not found")

    now = datetime.now(timezone.utc)
    doc = {
        "endorser_id": current_user.user_id,
        "endorser_name": current_user.full_name,
        "endorsed_id": req.endorsed_id,
        "skill": req.skill,
        "project_id": req.project_id,
        "project_name": proj["name"],
        "comment": req.comment,
        "created_at": now,
    }
    try:
        res = endorsements.insert_one(doc)
    except DuplicateKeyError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"You have already endorsed this user for {req.skill}",
        ) from error
    doc["_id"] = res.inserted_id

    create_notification(
        user_id=req.endorsed_id,
        notif_type="endorsement_received",
        title=f"Skill endorsed: {req.skill}",
        body=f"{current_user.full_name} endorsed your {req.skill} skill on {proj['name']}.",
        data={"project_id": req.project_id, "skill": req.skill},
    )
    return serialize_doc(doc) or {}


@app.get("/profiles/{user_id}/endorsements")
def read_user_endorsements(
    user_id: int,
    _: UserSummary = Depends(get_current_user),
) -> dict:
    return get_endorsement_summary(user_id)


@app.get("/public/profiles/{user_id}")
def read_public_profile(user_id: int) -> dict:
    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT user_id, full_name, experience_years, profile_visible, created_at
                FROM users
                WHERE user_id = %s
                """,
                (user_id,),
            )
            user = cur.fetchone()
            if not user or not user["profile_visible"]:
                raise HTTPException(status_code=404, detail="Public profile not found")

            cur.execute(
                """
                SELECT s.canonical_name
                FROM user_skills us
                JOIN skills s ON s.skill_id = us.skill_id
                WHERE us.user_id = %s
                ORDER BY s.canonical_name
                """,
                (user_id,),
            )
            skills = [row["canonical_name"] for row in cur.fetchall()]

    doc = profiles.find_one({"user_id": user_id}, {"_id": 0, "embedding": 0}) or {}
    endorsement_summary = get_endorsement_summary(user_id)
    return {
        "user_id": user["user_id"],
        "full_name": user["full_name"],
        "experience_years": float(user["experience_years"]),
        "bio": doc.get("bio", ""),
        "projects": doc.get("projects", []),
        "skills": skills or doc.get("skills_text", []),
        "endorsements": endorsement_summary,
    }
