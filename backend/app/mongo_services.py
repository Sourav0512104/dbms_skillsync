from datetime import datetime, timezone
from typing import Any

from bson import ObjectId

from .db import audit_logs, endorsements, messages, notifications, profiles


def serialize_doc(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    """Convert MongoDB BSON types (ObjectId, datetime) into JSON-safe values."""
    if doc is None:
        return None
    out: dict[str, Any] = {}
    for key, value in doc.items():
        if key == "_id":
            out["id"] = str(value)
        elif isinstance(value, ObjectId):
            out[key] = str(value)
        elif isinstance(value, datetime):
            out[key] = value.isoformat()
        else:
            out[key] = value
    return out


def record_profile_audit(
    user_id: int,
    action: str,
    changed_fields: list[str],
    snapshot: dict[str, Any],
) -> None:
    """Append an audit log entry for profile mutations (auto-expires via TTL)."""
    audit_logs.insert_one(
        {
            "user_id": user_id,
            "action": action,
            "changed_fields": changed_fields,
            "snapshot": snapshot,
            "timestamp": datetime.now(timezone.utc),
        }
    )


def create_notification(
    user_id: int,
    notif_type: str,
    title: str,
    body: str,
    data: dict[str, Any] | None = None,
) -> None:
    """Create an in-app notification document (auto-expires after 30 days)."""
    notifications.insert_one(
        {
            "user_id": user_id,
            "type": notif_type,
            "title": title,
            "body": body,
            "data": data or {},
            "read": False,
            "created_at": datetime.now(timezone.utc),
        }
    )


def get_skill_distribution(limit: int = 20) -> list[dict[str, Any]]:
    """Aggregate skill frequencies across all user_portfolios documents."""
    pipeline = [
        {"$unwind": "$skills_text"},
        {"$group": {"_id": {"$toLower": "$skills_text"}, "count": {"$sum": 1}}},
        {"$sort": {"count": -1, "_id": 1}},
        {"$limit": limit},
        {"$project": {"_id": 0, "skill": "$_id", "count": 1}},
    ]
    return list(profiles.aggregate(pipeline))


def get_profile_completeness_distribution() -> list[dict[str, Any]]:
    """Bucket profiles by completeness score (0-100) using MongoDB aggregation."""
    pipeline = [
        {
            "$project": {
                "score": {
                    "$multiply": [
                        25,
                        {
                            "$add": [
                                {"$cond": [{"$gt": [{"$strLenCP": {"$ifNull": ["$bio", ""]}}, 0]}, 1, 0]},
                                {"$cond": [{"$gt": [{"$strLenCP": {"$ifNull": ["$resume_text", ""]}}, 0]}, 1, 0]},
                                {"$cond": [{"$gt": [{"$size": {"$ifNull": ["$skills_text", []]}}, 0]}, 1, 0]},
                                {"$cond": [{"$gt": [{"$size": {"$ifNull": ["$projects", []]}}, 0]}, 1, 0]},
                            ]
                        },
                    ]
                }
            }
        },
        {
            "$bucket": {
                "groupBy": "$score",
                "boundaries": [0, 25, 50, 75, 100, 101],
                "default": "other",
                "output": {"count": {"$sum": 1}},
            }
        },
    ]
    buckets = list(profiles.aggregate(pipeline))
    return [{"score_bucket": b["_id"], "count": b["count"]} for b in buckets]


def get_embedding_coverage() -> dict[str, int | float]:
    """Compute how many profile documents have a generated 384-D embedding."""
    pipeline = [
        {
            "$group": {
                "_id": None,
                "total_profiles": {"$sum": 1},
                "with_embedding": {
                    "$sum": {
                        "$cond": [
                            {"$gt": [{"$size": {"$ifNull": ["$embedding", []]}}, 0]},
                            1,
                            0,
                        ]
                    }
                },
            }
        }
    ]
    result = list(profiles.aggregate(pipeline))
    if not result:
        return {"total_profiles": 0, "with_embedding": 0, "coverage_pct": 0.0}
    row = result[0]
    total = row["total_profiles"]
    with_emb = row["with_embedding"]
    return {
        "total_profiles": total,
        "with_embedding": with_emb,
        "coverage_pct": round((with_emb / total) * 100, 1) if total else 0.0,
    }


def search_profiles_text(query: str, limit: int = 20) -> list[dict[str, Any]]:
    """Run weighted MongoDB $text search across skills_text, bio, and resume_text."""
    cursor = (
        profiles.find(
            {"$text": {"$search": query}},
            {
                "_id": 0,
                "user_id": 1,
                "bio": 1,
                "skills_text": 1,
                "projects": 1,
                "text_score": {"$meta": "textScore"},
            },
        )
        .sort([("text_score", {"$meta": "textScore"})])
        .limit(limit)
    )
    return list(cursor)


def make_thread_id(user_a: int, user_b: int, role_id: int | None = None) -> str:
    low, high = sorted((user_a, user_b))
    if role_id is not None:
        return f"role_{role_id}_users_{low}_{high}"
    return f"dm_users_{low}_{high}"


def get_endorsement_summary(user_id: int) -> dict[str, Any]:
    """Return all endorsements for a user plus per-skill counts."""
    docs = [
        serialize_doc(d)
        for d in endorsements.find({"endorsed_id": user_id}).sort("created_at", -1)
    ]
    by_skill: dict[str, int] = {}
    for d in docs:
        if d:
            skill = d["skill"]
            by_skill[skill] = by_skill.get(skill, 0) + 1
    return {
        "total": len(docs),
        "by_skill": by_skill,
        "endorsements": docs,
    }


def count_unread_messages(user_id: int) -> int:
    return messages.count_documents({"recipient_id": user_id, "read": False})
