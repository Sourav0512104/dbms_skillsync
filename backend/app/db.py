import logging
import os

import psycopg
from psycopg.rows import dict_row
from pymongo import ASCENDING, DESCENDING, MongoClient, TEXT
from pymongo.errors import PyMongoError

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://skillsync:skillsync@localhost:5432/skillsync",
)
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
MONGO_DB = os.getenv("MONGO_DB", "skillsync")

mongo = MongoClient(MONGO_URL, serverSelectionTimeoutMS=5000)
mongo_db = mongo[MONGO_DB]
profiles = mongo_db["user_portfolios"]
contexts = mongo_db["project_context"]
audit_logs = mongo_db["profile_audit_log"]
notifications = mongo_db["notifications"]
messages = mongo_db["messages"]
endorsements = mongo_db["endorsements"]
role_assessments = mongo_db["role_assessments"]


def pg_conn() -> psycopg.Connection:
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


def _ensure_collection(name: str) -> None:
    if name not in mongo_db.list_collection_names():
        mongo_db.create_collection(name)


def setup_mongo_collections() -> None:
    """Create indexes, TTL policies, and JSON Schema validators for MongoDB."""
    for name in (
        "user_portfolios",
        "project_context",
        "profile_audit_log",
        "notifications",
        "messages",
        "endorsements",
        "role_assessments",
    ):
        _ensure_collection(name)

    try:
        mongo_db.command(
            "collMod",
            "user_portfolios",
            validator={
                "$jsonSchema": {
                    "bsonType": "object",
                    "required": ["user_id", "bio", "resume_text", "skills_text"],
                    "properties": {
                        "user_id": {"bsonType": ["int", "long"]},
                        "bio": {"bsonType": "string", "maxLength": 5000},
                        "resume_text": {"bsonType": "string", "maxLength": 20000},
                        "projects": {
                            "bsonType": "array",
                            "items": {"bsonType": "string"},
                        },
                        "skills_text": {
                            "bsonType": "array",
                            "items": {"bsonType": "string"},
                        },
                        "embedding": {
                            "bsonType": "array",
                            "items": {"bsonType": ["double", "int"]},
                        },
                    },
                }
            },
            validationLevel="moderate",
        )
        mongo_db.command(
            "collMod",
            "project_context",
            validator={
                "$jsonSchema": {
                    "bsonType": "object",
                    "required": ["project_id", "description"],
                    "properties": {
                        "project_id": {"bsonType": ["int", "long"]},
                        "owner_id": {"bsonType": ["int", "long"]},
                        "description": {"bsonType": "string", "maxLength": 10000},
                        "required_technologies": {
                            "bsonType": "array",
                            "items": {"bsonType": "string"},
                        },
                        "tech_stack_notes": {"bsonType": "string", "maxLength": 5000},
                        "project_goals": {
                            "bsonType": "array",
                            "items": {"bsonType": "string"},
                        },
                        "team_culture": {"bsonType": "string", "maxLength": 2000},
                        "context_embedding": {
                            "bsonType": "array",
                            "items": {"bsonType": ["double", "int"]},
                        },
                    },
                }
            },
            validationLevel="moderate",
        )
    except PyMongoError:
        logger.warning("Skipping MongoDB collMod schema validation setup", exc_info=True)

    profiles.create_index("user_id", unique=True)
    profiles.create_index(
        [("skills_text", TEXT), ("bio", TEXT), ("resume_text", TEXT)],
        weights={"skills_text": 10, "bio": 5, "resume_text": 3},
        name="profile_text_search",
    )

    contexts.create_index("project_id", unique=True)

    audit_logs.create_index([("user_id", ASCENDING), ("timestamp", DESCENDING)])
    audit_logs.create_index("timestamp", expireAfterSeconds=7_776_000)

    notifications.create_index(
        [("user_id", ASCENDING), ("read", ASCENDING), ("created_at", DESCENDING)]
    )
    notifications.create_index("created_at", expireAfterSeconds=2_592_000)

    messages.create_index([("thread_id", ASCENDING), ("created_at", ASCENDING)])
    messages.create_index([("recipient_id", ASCENDING), ("read", ASCENDING)])

    endorsements.create_index([("endorsed_id", ASCENDING), ("skill", ASCENDING)])
    endorsements.create_index(
        [("endorser_id", ASCENDING), ("endorsed_id", ASCENDING), ("skill", ASCENDING)],
        unique=True,
    )
    role_assessments.create_index([("user_id", ASCENDING), ("role_id", ASCENDING)])
