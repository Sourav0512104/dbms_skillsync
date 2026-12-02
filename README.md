# SkillSync Research Edition

## Hybrid Semantic Team Formation + Polyglot DBMS + Vector Search + Reranking + Workload Study

This is an expanded research-grade implementation of SkillSync. It uses PostgreSQL for structured transactional data, MongoDB for flexible profile documents, sentence embeddings for semantic matching, and a hybrid ranking pipeline. It also includes triggers, views, indexes, pgvector/HNSW experiments, concurrency testing, scale generation and workload-shift experiments.

## 1. What you are building

```text
User/Project Owner
      |
      v
Next.js web app --> FastAPI
       |              |
       |              +--> Password hashing + signed bearer tokens
       |                    User-scoped profile/application APIs
       +---- HttpOnly session cookie / same-origin API proxy
                       |
          +------------+-------------+
          |                          |
          v                          v
     PostgreSQL                   MongoDB
 structured state             profile documents
 users/projects/roles         resume/bio/projects
 skills/applications          384-D embeddings
 transactions                 |
 views/statistics             |
 indexes/HNSW*                |
          |                    |
          +---------+----------+
                    v
             Hybrid matcher
                    |
        structured eligibility filter
                    |
          BGE semantic scoring
                    |
       candidate-pool shortlist
                    |
             CrossEncoder reranker
                    |
       explainable final hybrid score
                    |
              ranked teammates
```

`*` pgvector is an experimental comparison arm; MongoDB is still the document store in the main architecture.

## 2. Why this is stronger than the original lab version

### Original foundation retained
- 3NF relational schema
- MongoDB document store
- sentence embeddings
- structured filter + semantic ranking
- transactions and row-level locking
- trigger and view
- indexes, extended statistics, materialized views
- synthetic scale
- before/after tuning
- workload shift
- exact vs ANN vector comparison

### Added research/engineering depth
1. **Two-stage ranking**: PostgreSQL filters eligible users; BGE scores the candidate profiles by semantic similarity; a CrossEncoder then reranks the bounded candidate pool. This follows the retrieve-and-rerank pattern described by Sentence Transformers, with SQL filters rather than a vector index providing the initial pool.
2. **Explainable ranking**: the final score exposes semantic/reranker, skill-overlap, experience and availability components.
3. **pgvector HNSW arm**: embeddings mirrored into PostgreSQL so exact vector search and HNSW can be compared experimentally.
4. **Concurrency experiment**: the role row is locked before a slot is consumed.
5. **Planner experiment**: correlated predicates are measured before and after extended statistics.
6. **Workload drift**: profile-heavy and analytics-heavy mixes are measured separately.
7. **Reproducibility**: fixed random seed, environment variables, benchmark scripts and experiment manifest.
8. **Explicit validity limits**: synthetic data and model scores are not presented as real hiring evidence.
9. **Account-based workflows**: password-hashed sign-up/sign-in, short-lived signed sessions, private profile editing, profile visibility controls and application history.
10. **Product UI**: responsive Next.js workspace for role discovery, matching, profile management and project insights.

## 3. Model stack

### Main embedding model
`BAAI/bge-small-en-v1.5`

- English dense-retrieval sentence encoder based on a 12-layer BERT model.
- The model has a 384-dimensional hidden size and a configured maximum sequence
  length of 512 tokens. Sentence Transformers uses the model's CLS-token pooling
  configuration; longer input is truncated to the model's configured maximum.
- `embed()` requests L2-normalized embeddings and returns `float32` NumPy arrays.
- The role vector is compared with each eligible candidate's profile vector by
  cosine similarity. With normalized vectors, cosine similarity is their dot
  product (the helper still computes the cosine formula explicitly).

The model is configurable through `EMBEDDING_MODEL`. The project creates role
text from the role title, type, minimum experience and required skills. Profile
text is built from bio, resume, projects and skills. Saved profile embeddings
are stored in MongoDB alongside the profile document.

### Baseline embedding model
`sentence-transformers/all-MiniLM-L6-v2`

This is an optional alternative encoder, not the current default. Set
`EMBEDDING_MODEL` before starting the API and seeder to compare it:

```bash
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

### Reranker
`cross-encoder/ms-marco-MiniLM-L6-v2`

This six-layer MiniLM CrossEncoder was trained for MS MARCO passage ranking.
It receives each role/profile text pair together, allowing attention across
both texts, and returns a raw relevance score. It runs only on the bounded
candidate pool because scoring pairs is more expensive than independently
encoding texts. Its scores are ranking signals, not probabilities, and the
model has not been fine-tuned on SkillSync teammate data.

### Actual matching flow and final score

1. PostgreSQL filters profile-visible users by availability and minimum
   experience, excludes the requesting user and users with an active
   application, orders by experience, then applies `candidate_pool`.
2. The BGE model embeds the role and computes cosine similarity against the
   candidate profile embeddings. Missing profile vectors are generated and
   stored in MongoDB on demand.
3. If reranking is enabled for the request, the CrossEncoder scores the role
   against each candidate profile. The API/UI currently requests reranking.
4. The reranker scores are min-max normalized **within this candidate set**,
   then combined with non-model features:

   ```text
   final =
       0.55 * normalized_reranker
     + 0.25 * skill_overlap
     + 0.10 * experience_score
     + 0.10 * availability_score
   ```

`skill_overlap` is the fraction of role-required skills present in the
candidate's skills. Experience is capped using the role minimum plus two
years; availability is capped at 20 hours/week. The final score is a relative
ranking value, not a probability or a hiring recommendation.

**Important distinction:** the visible **Search roles** box uses PostgreSQL
text matching on role titles, project names and skill names. It does not invoke
the embedding model. Semantic teammate matching runs when **Find teammates**
is clicked. The main matcher computes BGE similarity over the SQL-filtered
candidate pool; it does not use pgvector HNSW to create that pool. `profile_vectors`
and HNSW are a separate experimental comparison path.

Model references: [BGE small English v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5),
[MS MARCO MiniLM L6 CrossEncoder](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2),
and [Sentence Transformers retrieve-and-rerank](https://www.sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html).

## 4. Setup

### Option A — Docker (recommended)

Install Docker Desktop and ensure its engine is running. From PowerShell in
the repository root, copy `.env.example` to `.env` and replace the example JWT
secret with a unique random value of at least 32 characters:

```powershell
Copy-Item .env.example .env
$secret = python -c "import secrets; print(secrets.token_hex(32))"
(Get-Content .env) -replace '^JWT_SECRET_KEY=.*$', "JWT_SECRET_KEY=$secret" | Set-Content .env
```

The example PostgreSQL password is suitable only for local development. For a
local demo it is used consistently in both `POSTGRES_PASSWORD` and
`DATABASE_URL`. For any shared or deployed environment, replace it in both
places with a strong secret. Never commit `.env`.

Build and start all services:

```powershell
docker compose up --build -d
```

The `seed` service initializes the demo dataset automatically after PostgreSQL
and MongoDB become healthy. The web service waits for seeding to finish. On a
fresh database, the embedding model must be downloaded while the seed creates
profile embeddings; this may take several minutes. Wait for the seed to finish
before opening the app. Follow startup with:

```powershell
docker compose ps -a
docker compose logs -f seed
```

`seed` should end with exit code 0. Check the API and app at
http://localhost:8000/health and http://localhost:3000.

Compose starts these services:

| Service | Purpose | Host port |
|---|---|---:|
| `postgres` | Structured data, SQL functions/views/triggers, and pgvector | 5432 |
| `mongo` | Profile and project-context documents | 27017 |
| `api` | FastAPI backend | 8000 |
| `web` | Next.js frontend | 3000 |
| `seed` | One-shot demo-data initializer; exits after success | — |

If `seed` exits with a non-zero status, inspect `docker compose logs seed`.
The web service waits for successful seeding, so it may remain stopped until
the seed error is fixed.

The seeder creates 250 visible synthetic profiles with varied engineering,
design, research, data, and security experience, plus five sample projects and
20 open roles. These profiles are for matching demonstrations only and do not
have login credentials. Seeding is safe to rerun and preserves existing member
accounts and application data. To intentionally reset the application dataset,
pass `--reset`; this deletes existing accounts, projects, roles, applications,
and profiles:

```bash
docker compose exec api python -m app.bootstrap --reset
```

To rerun the non-destructive demo seed manually:

```bash
docker compose run --rm seed
```

Open:

- http://localhost:3000 — SkillSync web app
- http://localhost:8000/docs — API documentation
- http://localhost:8000/health — health check

Create an account from the web app. In **Explore roles**, choose **Post a role**
to announce a project opportunity: enter a project name and type, role title
and area, required skills, number of openings, and minimum experience. The new
role appears in discovery for other members to find teammates and apply.
New member profiles are private to teammate matching until the member opts in
from **My profile**. Passwords are Argon2-hashed; the web app stores short-lived
signed sessions in HttpOnly cookies and proxies authenticated API requests.

The CrossEncoder model is downloaded when the first teammate-match request is
made. Both models are cached in a named Docker volume for later starts.

To mirror demo embeddings into the experimental pgvector table:

```bash
docker compose exec api python scripts/seed_pgvector.py
```

The API and database images use named persistent volumes. The Next.js container
is a production build; source folders are not bind-mounted into runtime
containers. Change both `POSTGRES_PASSWORD` and the matching `DATABASE_URL` in
`.env` if you customize the local database password. Never use example
credentials or a development secret in a public deployment.

Stop the containers but keep database and model data:

```bash
docker compose down
```

**Destructive:** remove the containers and all named database/model-cache
volumes (this deletes PostgreSQL and MongoDB data):

```bash
docker compose down -v
```

### Existing database volumes

The SQL scripts in `sql/` are PostgreSQL image initialization scripts. They run
when the PostgreSQL data directory is first initialized, not on every restart.
If you change the schema after a volume already exists, apply a migration or
the needed SQL manually; rebuilding the image alone does not recreate that
database. Do not remove the volume unless you intentionally want to erase its
data.

## Database architecture

SkillSync uses PostgreSQL and MongoDB for different data responsibilities.
PostgreSQL is the source of truth for structured entities, relationships,
constraints, applications and capacity transactions. MongoDB stores flexible
profile documents and their embeddings. A `user_id` is copied into each Mongo
profile as an application-level link; there is no cross-database foreign key
or atomic transaction between the two databases.

### PostgreSQL tables and relationships

| Table | Purpose and relationships |
|---|---|
| `users` | Account identity (`full_name`, unique `email`, `password_hash`), visibility, weekly availability, experience, and creation time. |
| `projects` | Project owner (`owner_id` → `users.user_id`), name, type, status, and creation time. |
| `project_roles` | Parent project, title/type, total and filled slots, open/closed status, minimum experience, and creation time. |
| `skills` | Unique canonical skill name, category, and optional description. |
| `user_skills` | User-to-skill many-to-many junction, with proficiency (1–5) and years used. Composite primary key: `(user_id, skill_id)`. |
| `role_skills` | Role-to-skill many-to-many junction, with importance (1–5). Composite primary key: `(role_id, skill_id)`. |
| `applications` | User, role, status (`pending`, `accepted`, `rejected`, `withdrawn`), and applied time. A unique constraint prevents duplicate `(user_id, role_id)` records. |
| `milestones` | Project, title, due time, and completion state. |
| `profile_vectors` | Optional user-linked, 384-dimensional pgvector embedding and update time for vector-search experiments; not the main API's profile store. |
| `benchmark_events` | Range-partitioned research events; primary key: `(event_id, created_at)` to include the partition key. Optional user/project IDs are intentionally not foreign keys. |

Relationship sketch:

```text
users 1 ──< projects 1 ──< project_roles 1 ──< applications >── 1 users
  │                              │
  │                              └──< role_skills >── skills
  └──< user_skills >─────────────────────────────── skills
projects 1 ──< milestones
```

Primary keys identify rows; foreign keys protect references. `UNIQUE` and
`CHECK` constraints enforce rules such as unique email, valid role/application
statuses, bounded availability and proficiency, and valid slot counts. Some
foreign keys cascade deletes—for example, deleting a role removes its
role-skills and applications. The application-status and role-capacity logic
is defined in `sql/01_schema.sql`.

The design is normalized around entities: skill details live once in `skills`,
and the junction tables represent associations rather than repeating skill
columns or comma-separated skill lists in relational rows. The composite
primary keys on those junctions prevent duplicate associations. The
`benchmark_events` user/project IDs are not foreign keys; that table is
partitioned research data rather than part of the application relationship
graph.

### Functional dependencies and BCNF assessment

To justify BCNF, state the functional dependencies (FDs) that hold for the
application data, identify each relation's candidate keys, and check that
every determinant of a non-trivial FD is a superkey. Under the dependencies
shown below—and assuming there are no additional business rules that imply
other FDs—all PostgreSQL base tables shown here satisfy BCNF:

| Relation | Candidate key(s) | Non-trivial FD(s) |
|---|---|---|
| `users` | `user_id`; `email` | `user_id` or `email` → all other columns |
| `projects` | `project_id` | `project_id` → all other columns |
| `project_roles` | `role_id` | `role_id` → all other columns |
| `skills` | `skill_id`; `canonical_name` | `skill_id` or `canonical_name` → all other columns |
| `user_skills` | (`user_id`, `skill_id`) | (`user_id`, `skill_id`) → `proficiency`, `years_used` |
| `role_skills` | (`role_id`, `skill_id`) | (`role_id`, `skill_id`) → `importance` |
| `applications` | `application_id`; (`user_id`, `role_id`) | Either key → the other columns |
| `milestones` | `milestone_id` | `milestone_id` → all other columns |
| `profile_vectors` | `user_id` | `user_id` → `embedding`, `updated_at` |
| `benchmark_events` | (`event_id`, `created_at`) | (`event_id`, `created_at`) → all other columns |

For each listed FD, the determinant is a candidate key and therefore a
superkey, which is the BCNF test. The alternate keys for `users`, `skills`,
and `applications` follow from their `UNIQUE` constraints. For the
partitioned `benchmark_events` table, PostgreSQL requires a primary or unique
constraint to include the partition key, so its declared key is the pair
`(event_id, created_at)`. Foreign keys, `CHECK` constraints, and generated
IDs alone do not establish additional functional dependencies. The regular
and materialized views are derived queries, not base relations in this
assessment; MongoDB documents are also outside relational normal-form
analysis.

To inspect the candidate keys PostgreSQL actually enforces, run this query
against the initialized database. It should show the primary keys and the
alternate unique keys listed above:

For an existing Docker database volume, first apply the key migration from
PowerShell at the repository root, then open a PostgreSQL prompt:

```powershell
Get-Content .\sql\03_bcnf_keys.sql | docker compose exec -T postgres psql -U skillsync -d skillsync -v ON_ERROR_STOP=1
docker compose exec -it postgres psql -U skillsync -d skillsync
```

Fresh databases get the same key from `sql/01_schema.sql`; the migration is
safe to rerun.

```sql
SELECT c.relname AS relation,
       CASE con.contype WHEN 'p' THEN 'PRIMARY KEY' ELSE 'UNIQUE' END AS key_type,
       string_agg(a.attname, ', ' ORDER BY k.ordinality) AS key_columns
FROM pg_constraint con
JOIN pg_class c ON c.oid = con.conrelid
JOIN pg_namespace n ON n.oid = c.relnamespace
JOIN LATERAL unnest(con.conkey) WITH ORDINALITY AS k(attnum, ordinality)
    ON TRUE
JOIN pg_attribute a
    ON a.attrelid = c.oid AND a.attnum = k.attnum
WHERE n.nspname = 'public'
  AND c.relname IN (
      'users', 'projects', 'project_roles', 'skills', 'user_skills',
      'role_skills', 'applications', 'milestones', 'profile_vectors',
      'benchmark_events'
  )
  AND con.contype IN ('p', 'u')
GROUP BY c.relname, con.contype, con.conname
ORDER BY c.relname, key_type, key_columns;
```

This catalog check verifies declared keys, not every possible business FD:
BCNF's final proof also depends on the stated domain assumptions. For an
existing PostgreSQL volume, the migration adds the partition-compatible key
if missing and errors if a different primary key is already present.

### MongoDB collections and document shape

The configured MongoDB database is `skillsync`, with:

- `user_portfolios`: profile documents containing `user_id`, `bio`,
  `resume_text`, `projects`, `skills_text`, and an optional 384-number
  `embedding`. The API creates a unique index on `user_id`.
- `project_context`: collection configured for project context documents; it
  is not currently used by the main API workflow.

MongoDB is useful here because portfolio content is flexible and may vary in
shape. It stores source text and embeddings; structured skills and eligibility
attributes remain in PostgreSQL.

### Indexes, partitioning and vector extension

`sql/00_extensions.sql` enables pgvector (`vector`) and
`pg_stat_statements`. `sql/01_schema.sql` defines B-tree indexes for common
filters/joins, a partial index for open roles, a cosine HNSW index on
`profile_vectors`, and yearly range partitions for `benchmark_events`.
`sql/02_auth.sql` adds the partial index for visible users. Indexes improve
reads but consume storage and add write/update cost.

pgvector/HNSW is a research comparison path. The default matcher reads profile
vectors from MongoDB and computes cosine similarity in Python after SQL
eligibility filtering; it does not query the HNSW index.

### View types used and discussed

- **Regular view (virtual view):** stores a query definition and evaluates it
  when queried. `project_application_summary` joins projects, roles and
  applications and computes status counts. The Insights API reads this view,
  so it reflects current base-table data.
- **Materialized view:** stores query results as a snapshot and must be
  refreshed. `project_monthly_application_stats` summarizes applications by
  project and month. The seed refreshes it when it exists; application writes
  do not automatically refresh it.
- **Updatable view:** some simple regular views can accept writes that
  PostgreSQL translates to base-table writes. The project summary is an
  aggregate/join view and is for reading, not direct updates.
- **Temporary view:** a session-scoped view, removed when the session ends;
  none is defined by this project.
- **Recursive view/query:** uses recursive SQL for hierarchical data; none is
  defined by this project.

### Trigger vs function

A **trigger** is database logic automatically invoked by a configured table
event. Triggers are commonly distinguished by timing (`BEFORE`, `AFTER`, or
`INSTEAD OF`), event (`INSERT`, `UPDATE`, or `DELETE`), and scope (once per
affected row or once per SQL statement). `trg_close_full_role` is a row-level
`BEFORE INSERT OR UPDATE OF
slots_filled, slots_total` trigger on `project_roles`. Its function,
`close_full_role()`, changes `NEW.status` to `closed` when the role is full.
It only closes full roles; it does not increment slots or automatically reopen
a closed role.

MongoDB has no trigger defined in this project. The project’s automatic
role-closing behavior is a PostgreSQL trigger; MongoDB profile writes are made
explicitly by the API/seeder.

`apply_to_role(user_id, role_id)` is a separate PostgreSQL function called by
the API, not a trigger. It locks the role row using `FOR UPDATE`, checks
availability and duplicate active applications, inserts/reactivates the
application, then increments `slots_filled`. PostgreSQL executes those steps
in the caller's transaction. The row lock prevents concurrent requests from
consuming the same final slot.

## Important Database Queries (PostgreSQL & MongoDB)

Use these curated, optimal queries for **record book screenshots** and system verification. They cover the full polyglot architecture: relational integrity, concurrency locking, triggers, views, query plans, document validation, weighted text search, TTL collections, and aggregation pipelines.

### PostgreSQL (`psql`)

Connect to the PostgreSQL container:

```powershell
docker compose exec postgres psql -U skillsync -d skillsync
```

Set clean output formatting once inside `psql`:

```sql
\pset pager off
```

#### 1. Schema, Tables & Foreign-Key Integrity

```sql
\dt

SELECT tc.table_name, kcu.column_name,
       ccu.table_name AS references_table,
       ccu.column_name AS references_column
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu
  ON tc.constraint_name = kcu.constraint_name
 AND tc.table_schema = kcu.table_schema
JOIN information_schema.constraint_column_usage ccu
  ON ccu.constraint_name = tc.constraint_name
 AND ccu.table_schema = tc.table_schema
WHERE tc.constraint_type = 'FOREIGN KEY'
  AND tc.table_schema = 'public'
ORDER BY tc.table_name, kcu.column_name;
```

#### 2. Open Roles with Aggregated Required Skills (Uses Partial Index `idx_roles_open`)

```sql
SELECT r.role_id, r.title, r.role_type,
       r.slots_filled || '/' || r.slots_total AS slots,
       p.name AS project_name,
       COALESCE(array_agg(DISTINCT s.canonical_name) FILTER (WHERE s.skill_id IS NOT NULL), ARRAY[]::text[]) AS skills
FROM project_roles r
JOIN projects p ON p.project_id = r.project_id
LEFT JOIN role_skills rs ON rs.role_id = r.role_id
LEFT JOIN skills s ON s.skill_id = rs.skill_id
WHERE r.status = 'open' AND p.status = 'open'
GROUP BY r.role_id, p.project_id
ORDER BY r.role_id
LIMIT 10;
```

#### 3. Structured Candidate Eligibility Filter (Anti-Join + `idx_users_visible`)

```sql
SELECT u.user_id, u.full_name, u.availability_hours, u.experience_years,
       COALESCE(array_agg(s.canonical_name) FILTER (WHERE s.skill_id IS NOT NULL), ARRAY[]::text[]) AS skills
FROM users u
LEFT JOIN user_skills us ON us.user_id = u.user_id
LEFT JOIN skills s ON s.skill_id = us.skill_id
WHERE u.profile_visible = TRUE
  AND u.availability_hours >= 5
  AND u.experience_years >= 1.0
  AND NOT EXISTS (
      SELECT 1 FROM applications a
      WHERE a.user_id = u.user_id AND a.role_id = 1 AND a.status IN ('pending', 'accepted')
  )
GROUP BY u.user_id
ORDER BY u.experience_years DESC
LIMIT 10;
```

#### 4. Live View & Materialized View Analytics

```sql
SELECT project_id, name, total_applications, accepted, pending, rejected
FROM project_application_summary
ORDER BY total_applications DESC, project_id;

REFRESH MATERIALIZED VIEW project_monthly_application_stats;
SELECT * FROM project_monthly_application_stats ORDER BY month_start DESC;
```

#### 5. Skill Demand Across Open Roles (Platform Insights)

```sql
SELECT s.canonical_name AS skill, s.category, COUNT(*)::int AS open_role_demand
FROM role_skills rs
JOIN skills s ON s.skill_id = rs.skill_id
JOIN project_roles r ON r.role_id = rs.role_id
WHERE r.status = 'open'
GROUP BY s.skill_id
ORDER BY open_role_demand DESC, s.canonical_name
LIMIT 10;
```

#### 6. Row-Level Locking Function (`apply_to_role`) & Auto-Close Trigger (`trg_close_full_role`)

```sql
SELECT pg_get_functiondef('apply_to_role(bigint,bigint)'::regprocedure);
SELECT pg_get_functiondef('close_full_role()'::regprocedure);

-- Safe rollback demonstration of the BEFORE UPDATE trigger closing a full role:
BEGIN;
UPDATE project_roles
SET slots_filled = slots_total
WHERE role_id = (
    SELECT role_id FROM project_roles
    WHERE status = 'open' AND slots_filled < slots_total
    ORDER BY role_id LIMIT 1
)
RETURNING role_id, title, slots_filled, slots_total, status;
ROLLBACK;
```

#### 7. Query Execution Plan & Buffer Activity (`EXPLAIN ANALYZE`)

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT u.user_id, u.full_name, u.experience_years
FROM users u
WHERE u.profile_visible = TRUE AND u.availability_hours >= 10
ORDER BY u.experience_years DESC
LIMIT 20;
```

---

### MongoDB (`mongosh`)

Connect to the MongoDB container:

```powershell
docker compose exec mongo mongosh skillsync
```

#### 1. Collections, Document Counts & Index Overview (Unique, Text, Compound, TTL)

```javascript
show collections

db.user_portfolios.getIndexes()
db.notifications.getIndexes()
db.profile_audit_log.getIndexes()
```

#### 2. JSON Schema Validation Rules (`$jsonSchema`)

```javascript
db.getCollectionInfos({ name: { $in: ["user_portfolios", "project_context"] } })
  .map(c => ({ name: c.name, validator: c.options.validator }))
```

#### 3. Profile Document & 384-D Vector Embedding Verification

```javascript
db.user_portfolios.findOne(
  { embedding: { $exists: true } },
  { _id: 0, user_id: 1, skills_text: 1, bio: 1, embedding_dims: { $size: "$embedding" } }
)
```

#### 4. Activated `project_context` Document Inspection

```javascript
db.project_context.findOne(
  {},
  { _id: 0, project_id: 1, required_technologies: 1, team_culture: 1, context_dims: { $size: "$context_embedding" } }
)
```

#### 5. Weighted Full-Text Search (`$text` + `textScore`)

```javascript
db.user_portfolios.find(
  { $text: { $search: "Python FastAPI" } },
  { _id: 0, user_id: 1, skills_text: 1, text_score: { $meta: "textScore" } }
).sort({ text_score: { $meta: "textScore" } }).limit(5)
```

#### 6. Aggregation Pipeline — Top Skill Supply Distribution (`$unwind` + `$group`)

```javascript
db.user_portfolios.aggregate([
  { $unwind: "$skills_text" },
  { $group: { _id: { $toLower: "$skills_text" }, candidate_count: { $sum: 1 } } },
  { $sort: { candidate_count: -1, _id: 1 } },
  { $limit: 10 },
  { $project: { _id: 0, skill: "$_id", candidate_count: 1 } }
])
```

#### 7. Aggregation Pipeline — Profile Completeness Buckets (`$bucket`) & Embedding Coverage

```javascript
db.user_portfolios.aggregate([
  {
    $project: {
      score: {
        $multiply: [25, {
          $add: [
            { $cond: [{ $gt: [{ $strLenCP: { $ifNull: ["$bio", ""] } }, 0] }, 1, 0] },
            { $cond: [{ $gt: [{ $strLenCP: { $ifNull: ["$resume_text", ""] } }, 0] }, 1, 0] },
            { $cond: [{ $gt: [{ $size: { $ifNull: ["$skills_text", []] } }, 0] }, 1, 0] },
            { $cond: [{ $gt: [{ $size: { $ifNull: ["$projects", []] } }, 0] }, 1, 0] }
          ]
        }]
      }
    }
  },
  { $bucket: { groupBy: "$score", boundaries: [0, 25, 50, 75, 100, 101], default: "other", output: { profiles: { $sum: 1 } } } }
])
```

#### 8. Platform Addon Collections Snapshot (`notifications`, `messages`, `endorsements`, `role_assessments`, `profile_audit_log`)

```javascript
printjson({
  user_portfolios: db.user_portfolios.countDocuments({}),
  project_context: db.project_context.countDocuments({}),
  notifications: db.notifications.countDocuments({}),
  messages: db.messages.countDocuments({}),
  endorsements: db.endorsements.countDocuments({}),
  role_assessments: db.role_assessments.countDocuments({}),
  profile_audit_log: db.profile_audit_log.countDocuments({})
})
```

## 5. Demo workflow

### Demo 1 — semantic matching

1. Start the stack and create an account.
2. Add skills, experience, availability and a short introduction to your profile.
3. Choose whether your profile can be considered for teammate matching.
4. Open **Explore roles** and search by project, role, or area of work. This is
   ordinary PostgreSQL text search, not semantic model search.
5. Click **Find teammates** to run semantic matching on eligible,
   profile-visible candidates.
6. Explain the combined ranking features. The UI shows the final match score
   and candidate attributes; the `/match` API response also includes component
   scores such as the reranker, skill overlap, experience and availability.

Then explain the key idea:

```text
"component-based JavaScript interfaces with TypeScript"
             ≈ semantic meaning ≈
"React / Next.js / TypeScript frontend experience"
```

This is the failure mode of exact keyword matching that motivated the supplied problem statement.

### Demo 2 — compare reranking modes

The frontend currently sends `rerank: true` for teammate matches. To compare
with CrossEncoder reranking disabled, call the authenticated `/match` API with
`"rerank": false` and compare the returned ranking and latency. This still uses
BGE cosine similarity plus the skill, experience and availability features;
it only skips CrossEncoder scoring. In this mode, the implementation uses the
BGE cosine score in the scoring slot otherwise filled by the CrossEncoder
score.

This gives a direct ablation:

```text
BGE similarity + structured features
vs
BGE + CrossEncoder
```

Record ranking changes and latency.

### Demo 3 — transaction/concurrency

Choose a role with two slots. Fill one slot first, then run:

```bash
docker compose exec api python scripts/concurrency_demo.py
```

Multiple sessions attempt to consume the remaining capacity. The database function locks the role row with `FOR UPDATE`, so the final slot cannot be consumed twice.

### Demo 4 — DBMS tuning

Generate scale data first:

```bash
docker compose exec api python benchmarks/generate_scale.py --users 100000 --events 500000
```

Then:

```bash
docker compose exec api python benchmarks/run_sql_benchmark.py
```

Compare:

```text
results/before_tuning.csv
results/after_tuning.csv
results/latency_before_after.csv
```

Use `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` to discuss execution time, planner estimates and buffer activity.

### Demo 5 — vector indexing

```bash
docker compose exec api python scripts/seed_pgvector.py
docker compose exec api python benchmarks/vector_benchmark.py
```

The script compares exact cosine search in NumPy with PostgreSQL pgvector HNSW and reports Recall@10.

### Demo 6 — workload shift

```bash
docker compose exec api python benchmarks/workload_shift.py
```

Discuss why a system optimized for one query mix may behave differently after the workload changes.

## 6. Research experiments

### E1: lexical vs dense vs reranked

Build a labeled evaluation set of at least 50 pairs. Include exact matches, paraphrases, synonyms, irrelevant profiles and ambiguous profiles.

Report:

- Precision@5
- Recall@10
- MRR
- nDCG@10
- retrieval latency
- reranking latency

### E2: exact vs HNSW

Use exact nearest-neighbor results as the reference. Vary:

```text
ef_search = 16, 32, 64, 128
```

Measure:

```text
Recall@10
median latency
p95 latency
```

### E3: SQL tuning

Run the same query set:

1. baseline
2. composite/partial indexes
3. extended statistics
4. materialized view

Capture:

```text
execution time
planning time
estimated rows
actual rows
shared hit blocks
shared read blocks
```

### E4: workload shift

W1:

```text
80% profile search
20% analytics
```

W2:

```text
30% profile search
70% analytics
```

Report how latency changes and which indexes/views become more or less useful.

### E5: storage comparison

For a separate stretch experiment, implement the same profile object in:

1. normalized PostgreSQL
2. PostgreSQL JSONB
3. MongoDB

Run identical operations:

- point lookup
- nested-field filter
- update
- full-document read
- vector retrieval where supported

## 7. Database features to point out in the viva

| Feature | Where | Why it matters |
|---|---|---|
| PK/FK | PostgreSQL | integrity |
| UNIQUE/CHECK | PostgreSQL | domain constraints |
| M:N tables | user_skills / role_skills | normalization |
| transaction | apply_to_role | atomic capacity update |
| `FOR UPDATE` | apply_to_role | race prevention |
| trigger | project_roles | automatic role closure |
| view | project_application_summary | reusable relational query |
| materialized view | monthly stats | precomputed analytics |
| B-tree/partial index | filters/joins | access path |
| extended statistics | users | planner estimation |
| partitioning | benchmark_events | scale/time locality |
| pg_stat_statements | PostgreSQL | query workload telemetry |
| pgvector HNSW | profile_vectors | ANN experiment |
| MongoDB | profiles/context | heterogeneous documents |

## 8. Why this is a research-grade DBMS project

A normal DBMS mini-project stops at CRUD + a UI. This one produces empirical evidence about:

```text
data model
   ↓
query design
   ↓
semantic retrieval
   ↓
vector index
   ↓
transaction correctness
   ↓
planner behavior
   ↓
index/statistics tuning
   ↓
workload shift
   ↓
measured trade-offs
```

The project does **not** claim that BGE, HNSW or CrossEncoders are novel algorithms. The research value is the controlled, reproducible system-level study and the comparison of alternatives.

## 9. Final report structure

1. Abstract
2. Introduction
3. Problem statement
4. Research questions and hypotheses
5. Related technologies
6. Requirements
7. ER model
8. Functional dependencies and normalization
9. PostgreSQL schema
10. MongoDB document model
11. Hybrid matching architecture
12. Embedding model and reranker
13. Concurrency design
14. Query workload
15. Experimental methodology
16. Matching-quality results
17. DBMS performance results
18. Vector exact-vs-HNSW results
19. Workload-shift results
20. Storage comparison
21. Threats to validity
22. Limitations
23. Conclusion
24. References

## 10. Key research questions for the viva

**Q: Why not SQL only?**
Structured records require integrity and transactions. Portfolio/resume data is heterogeneous. The project experimentally tests the polyglot choice rather than assuming it.

**Q: Why not Mongo only?**
The application has relational integrity and concurrency requirements. PostgreSQL gives a natural relational representation and rich query-planning/tuning facilities.

**Q: Why embeddings?**
Literal keyword matching misses semantic equivalents and paraphrases.

**Q: Why two stages?**
PostgreSQL first applies eligibility filters and caps the candidate pool. BGE
supplies semantic similarity within that pool, then the more expensive
CrossEncoder reranks the candidate/profile pairs. The current API does not use
HNSW to retrieve this pool.

**Q: Why HNSW?**
Exact search scans all vectors. HNSW uses an approximate graph index to trade recall for speed/memory/build cost.

**Q: Why extended statistics?**
Single-column statistics can be insufficient when predicates are correlated. Multivariate statistics provide the planner additional information.

**Q: Why synthetic data?**
Real student profiles are unavailable and would raise privacy issues. Synthetic data enables controlled scale experiments, but the report must clearly state that limitation.

**Q: What is novel?**
Do not say the embedding model or HNSW is novel. The contribution is the integrated, reproducible DBMS experiment and the analysis of how retrieval, storage and database tuning interact under changing workloads.
