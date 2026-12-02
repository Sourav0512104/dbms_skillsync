from typing import Any

# Domain & skill knowledge bank for dynamic role-specific evaluations.
SKILL_QUESTIONS: dict[str, dict[str, Any]] = {
    "python": {
        "question": "Which Python construct is best suited for managing resources like database connections so they always close cleanly?",
        "options": [
            "A context manager using the 'with' statement",
            "A global variable initialized at module import",
            "A recursive lambda function",
            "An unguarded try-pass block",
        ],
        "correct_index": 0,
    },
    "fastapi": {
        "question": "In FastAPI, what is the primary role of Pydantic models in request handlers?",
        "options": [
            "Compiling Python bytecode to WebAssembly",
            "Automatic request validation, parsing, and OpenAPI schema generation",
            "Replacing PostgreSQL foreign key constraints",
            "Managing Docker container networking",
        ],
        "correct_index": 1,
    },
    "postgresql": {
        "question": "When two concurrent transactions try to claim the last remaining slot in a PostgreSQL row, which clause prevents double-booking?",
        "options": [
            "ORDER BY RANDOM()",
            "SELECT ... FOR UPDATE",
            "GROUP BY HAVING COUNT(*) > 1",
            "EXPLAIN ANALYZE",
        ],
        "correct_index": 1,
    },
    "mongodb": {
        "question": "Which MongoDB feature automatically deletes temporary documents such as notifications or audit logs after a set duration?",
        "options": [
            "TTL (Time-To-Live) index on a date field",
            "Capped aggregation $unwind stage",
            "Unique sparse index on _id",
            "MapReduce sharding key",
        ],
        "correct_index": 0,
    },
    "react": {
        "question": "In React, why should list items have a stable, unique 'key' prop instead of an array index when items can be reordered?",
        "options": [
            "It encrypts props before sending them to the DOM",
            "It helps React accurately track item identity across renders and avoid state bugs",
            "It forces synchronous server-side rendering on every click",
            "It disables CSS flexbox wrapping",
        ],
        "correct_index": 1,
    },
    "next.js": {
        "question": "In Next.js App Router, what is a key advantage of Server Components for data fetching?",
        "options": [
            "They run only inside Web Workers in the browser",
            "They fetch data on the server without shipping component JavaScript to the client bundle",
            "They automatically bypass all API authentication",
            "They store all state in browser localStorage",
        ],
        "correct_index": 1,
    },
    "typescript": {
        "question": "What does TypeScript's 'unknown' type enforce compared to 'any'?",
        "options": [
            "It allows calling any method without checks",
            "It requires type narrowing or checking before performing operations on the value",
            "It converts all numbers to strings at runtime",
            "It disables strict null checks",
        ],
        "correct_index": 1,
    },
    "pytorch": {
        "question": "During PyTorch model evaluation/inference, why do we wrap the forward pass in 'with torch.no_grad():'?",
        "options": [
            "To disable gradient tracking, reducing memory usage and speeding up inference",
            "To randomly drop 50% of neurons for regularization",
            "To automatically convert weights to SQL tables",
            "To increase learning rate dynamically",
        ],
        "correct_index": 0,
    },
    "nlp": {
        "question": "Why does a retrieve-and-rerank pipeline use a bi-encoder first and a cross-encoder second?",
        "options": [
            "Bi-encoders are fast for vector retrieval; cross-encoders jointly attend over query-doc pairs for higher precision on a small shortlist",
            "Cross-encoders cannot process text longer than 5 words",
            "Bi-encoders only work on images",
            "Cross-encoders require no GPU or CPU computation",
        ],
        "correct_index": 0,
    },
    "docker": {
        "question": "Why should dependency installation (e.g. requirements.txt) appear before copying application source code in a Dockerfile?",
        "options": [
            "Docker ignores COPY commands if RUN appears after them",
            "To leverage layer caching so dependencies aren't reinstalled on every code edit",
            "To run containers as root by default",
            "To disable multi-stage builds",
        ],
        "correct_index": 1,
    },
    "kubernetes": {
        "question": "Which Kubernetes object ensures a specified number of pod replicas are running and supports rolling updates?",
        "options": [
            "ConfigMap",
            "Deployment",
            "PersistentVolumeClaim",
            "Ingress",
        ],
        "correct_index": 1,
    },
    "figma": {
        "question": "In Figma, what is the primary benefit of using Components and Auto Layout?",
        "options": [
            "Compiling designs directly into PostgreSQL migrations",
            "Maintaining reusable, consistent UI patterns that adapt cleanly to content changes",
            "Automatically hosting production APIs",
            "Encrypting vector layers",
        ],
        "correct_index": 1,
    },
    "cybersecurity": {
        "question": "Why should user passwords be hashed with Argon2 or bcrypt rather than SHA-256?",
        "options": [
            "SHA-256 cannot hash strings longer than 8 characters",
            "Argon2/bcrypt are intentionally slow and memory-hard with per-user salts, resisting brute-force attacks",
            "Argon2 allows decrypting passwords back to plaintext for support",
            "SHA-256 is only for TLS certificates",
        ],
        "correct_index": 1,
    },
    "pandas": {
        "question": "In Pandas, which operation is best for combining two DataFrames on a shared key column?",
        "options": [
            "pd.merge()",
            "df.describe()",
            "df.dropna()",
            "df.transpose()",
        ],
        "correct_index": 0,
    },
    "statistics": {
        "question": "Why is reporting both median and p95 latency more informative than reporting only the mean latency?",
        "options": [
            "Mean latency hides tail latency spikes experienced by the slowest 5% of requests",
            "Median latency is always larger than p95",
            "p95 ignores all outliers above the 50th percentile",
            "Mean cannot be computed for positive numbers",
        ],
        "correct_index": 0,
    },
}

ROLE_TYPE_QUESTIONS: dict[str, list[dict[str, Any]]] = {
    "backend": [
        {
            "question": "Which HTTP status code is most appropriate when a client attempts to create a duplicate resource that violates a uniqueness constraint?",
            "options": ["200 OK", "409 Conflict", "302 Found", "502 Bad Gateway"],
            "correct_index": 1,
        },
        {
            "question": "What is the main purpose of database connection pooling or short-lived transactions in a backend API?",
            "options": [
                "Avoiding lock contention and connection exhaustion under concurrent traffic",
                "Storing CSS files inside SQL tables",
                "Eliminating the need for input validation",
                "Running frontend React hooks on the database server",
            ],
            "correct_index": 0,
        },
    ],
    "frontend": [
        {
            "question": "Which practice most directly improves accessibility for keyboard and screen-reader users in interactive web apps?",
            "options": [
                "Using semantic HTML buttons/labels with proper aria attributes and focus states",
                "Replacing all buttons with clickable <div> elements",
                "Removing all outline styles on focus",
                "Loading all text as PNG images",
            ],
            "correct_index": 0,
        },
        {
            "question": "Why should authenticated session tokens be stored in HttpOnly cookies rather than localStorage?",
            "options": [
                "HttpOnly cookies cannot be read by JavaScript, mitigating XSS token theft",
                "localStorage is cleared every 5 seconds",
                "HttpOnly cookies bypass HTTPS encryption",
                "localStorage only accepts integers",
            ],
            "correct_index": 0,
        },
    ],
    "ml": [
        {
            "question": "Why must you keep a final evaluation test set separate from hyperparameter tuning?",
            "options": [
                "To prevent data leakage and overly optimistic performance estimates",
                "Because models cannot run inference on test data",
                "To double the training dataset size",
                "To skip normalization steps",
            ],
            "correct_index": 0,
        },
        {
            "question": "When embeddings are L2-normalized, what does cosine similarity between two vectors equal?",
            "options": [
                "Their dot product",
                "Their Euclidean distance squared",
                "The sum of their dimensions",
                "Always 1.0",
            ],
            "correct_index": 0,
        },
    ],
    "data": [
        {
            "question": "What is the benefit of a materialized view over a regular view for heavy analytical aggregations?",
            "options": [
                "It stores precomputed query results on disk for fast reads, refreshed periodically",
                "It automatically creates foreign keys on every table",
                "It prevents any INSERTs into base tables",
                "It stores unstructured JSON documents without schemas",
            ],
            "correct_index": 0,
        },
        {
            "question": "Which metric best measures ranking quality when top-ranked results matter more than lower-ranked ones?",
            "options": ["nDCG@K", "Total row count", "Table disk size", "Standard deviation of IDs"],
            "correct_index": 0,
        },
    ],
    "devops": [
        {
            "question": "What is the purpose of a container healthcheck in Docker Compose?",
            "options": [
                "To ensure dependent services wait until the service is actually ready to accept traffic",
                "To automatically push images to Docker Hub",
                "To format Python code on startup",
                "To delete persistent volumes on restart",
            ],
            "correct_index": 0,
        },
    ],
    "design": [
        {
            "question": "When designing a complex multi-step workflow, what helps reduce user cognitive load?",
            "options": [
                "Progressive disclosure, clear visual hierarchy, and immediate feedback on actions",
                "Showing every advanced setting on the landing screen at once",
                "Using low-contrast gray text on light gray backgrounds",
                "Hiding error messages until page reload",
            ],
            "correct_index": 0,
        },
    ],
    "security": [
        {
            "question": "How do parameterized SQL queries prevent SQL injection?",
            "options": [
                "They separate SQL code structure from user-supplied data values at the driver/database level",
                "They encrypt the database password in the frontend",
                "They block all SELECT queries",
                "They convert integers to floats",
            ],
            "correct_index": 0,
        },
    ],
    "research": [
        {
            "question": "In an ablation study, why do we change only one component (e.g. toggling reranking) at a time?",
            "options": [
                "To isolate and measure the exact causal impact of that single component",
                "To avoid running any baseline comparison",
                "To make the experiment non-reproducible",
                "To increase variance in the results",
            ],
            "correct_index": 0,
        },
    ],
}

GENERAL_COLLAB_QUESTIONS: list[dict[str, Any]] = [
    {
        "question": "When joining a cross-functional project team, what is the most effective way to unblock early integration?",
        "options": [
            "Agreeing on clear API/data contracts and milestones early with teammates",
            "Working in isolation until the final deadline without sharing progress",
            "Skipping version control and emailing zip files",
            "Changing shared schemas without notifying other contributors",
        ],
        "correct_index": 0,
    },
    {
        "question": "What makes a pull request or deliverable easiest for teammates to review?",
        "options": [
            "Focused, well-tested changes with a concise summary of what changed and why",
            "Bundling 5 unrelated features and 40 formatted files into one commit",
            "Deleting existing tests so CI passes faster",
            "Leaving hardcoded secrets in configuration files",
        ],
        "correct_index": 0,
    },
]


def build_role_assessment(
    role_id: int,
    title: str,
    role_type: str,
    skills: list[str],
) -> list[dict[str, Any]]:
    """Build a deterministic 3-question knowledge evaluation tailored to a role."""
    selected: list[dict[str, Any]] = []
    seen_questions: set[str] = set()

    for skill in skills:
        q = SKILL_QUESTIONS.get(skill.strip().lower())
        if q and q["question"] not in seen_questions:
            selected.append({**q, "topic": skill})
            seen_questions.add(q["question"])
        if len(selected) >= 2:
            break

    for q in ROLE_TYPE_QUESTIONS.get(role_type.lower(), []):
        if q["question"] not in seen_questions:
            selected.append({**q, "topic": role_type})
            seen_questions.add(q["question"])
        if len(selected) >= 3:
            break

    for q in GENERAL_COLLAB_QUESTIONS:
        if len(selected) >= 3:
            break
        if q["question"] not in seen_questions:
            selected.append({**q, "topic": title})
            seen_questions.add(q["question"])

    return selected[:3]


def get_public_assessment(
    role_id: int,
    title: str,
    role_type: str,
    skills: list[str],
) -> list[dict[str, Any]]:
    """Return questions without revealing correct_index."""
    questions = build_role_assessment(role_id, title, role_type, skills)
    return [
        {
            "index": idx,
            "topic": q["topic"],
            "question": q["question"],
            "options": q["options"],
        }
        for idx, q in enumerate(questions)
    ]


def grade_assessment(
    role_id: int,
    title: str,
    role_type: str,
    skills: list[str],
    answers: list[int],
) -> dict[str, Any]:
    questions = build_role_assessment(role_id, title, role_type, skills)
    total = len(questions)
    correct = 0
    for idx, q in enumerate(questions):
        if idx < len(answers) and answers[idx] == q["correct_index"]:
            correct += 1
    percentage = round((correct / total) * 100) if total else 100
    return {
        "score": correct,
        "total": total,
        "percentage": percentage,
        "passed": percentage >= 60,
    }
