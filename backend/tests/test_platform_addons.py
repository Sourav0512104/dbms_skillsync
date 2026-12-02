import os
import unittest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

os.environ["JWT_SECRET_KEY"] = "focused-auth-test-secret-0123456789"

from bson import ObjectId
from pydantic import ValidationError

from app.assessment import build_role_assessment, get_public_assessment, grade_assessment
from app.models import (
    ApplicationStatusUpdate,
    EndorsementCreate,
    MessageCreate,
    MilestoneCreate,
    ProjectContextCreate,
)
from app.mongo_services import (
    create_notification,
    get_endorsement_summary,
    make_thread_id,
    record_profile_audit,
    serialize_doc,
)


class PlatformModelTests(unittest.TestCase):
    def test_project_context_normalizes_lists(self) -> None:
        ctx = ProjectContextCreate(
            project_id=5,
            description="Healthcare triage AI",
            required_technologies=[" Python ", "PyTorch", " "],
            project_goals=[" Ship MVP ", ""],
            team_culture="Async-first",
        )
        self.assertEqual(ctx.required_technologies, ["Python", "PyTorch"])
        self.assertEqual(ctx.project_goals, ["Ship MVP"])

    def test_application_status_update_validates_enum(self) -> None:
        valid = ApplicationStatusUpdate(status="accepted")
        self.assertEqual(valid.status, "accepted")
        with self.assertRaises(ValidationError):
            ApplicationStatusUpdate(status="pending")  # type: ignore[arg-type]

    def test_message_create_rejects_empty_body(self) -> None:
        with self.assertRaises(ValidationError):
            MessageCreate(recipient_id=2, body="   ")

    def test_endorsement_create_strips_fields(self) -> None:
        end = EndorsementCreate(
            endorsed_id=4,
            skill=" FastAPI ",
            project_id=1,
            comment=" Great API design ",
        )
        self.assertEqual(end.skill, "FastAPI")
        self.assertEqual(end.comment, "Great API design")

    def test_milestone_create_validates_title_length(self) -> None:
        with self.assertRaises(ValidationError):
            MilestoneCreate(title=" ", due_at="2026-12-31T00:00:00Z")


class MongoServiceTests(unittest.TestCase):
    def test_serialize_doc_converts_objectid_and_datetime(self) -> None:
        oid = ObjectId()
        now = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
        out = serialize_doc({"_id": oid, "created_at": now, "title": "Hello"})
        assert out is not None
        self.assertEqual(out["id"], str(oid))
        self.assertEqual(out["created_at"], now.isoformat())
        self.assertEqual(out["title"], "Hello")
        self.assertIsNone(serialize_doc(None))

    def test_make_thread_id_is_symmetric(self) -> None:
        self.assertEqual(make_thread_id(10, 3, role_id=7), "role_7_users_3_10")
        self.assertEqual(make_thread_id(3, 10, role_id=7), "role_7_users_3_10")
        self.assertEqual(make_thread_id(10, 3), "dm_users_3_10")

    def test_record_profile_audit_inserts_document(self) -> None:
        mock_audit = MagicMock()
        with patch("app.mongo_services.audit_logs", mock_audit):
            record_profile_audit(42, "profile_updated", ["bio"], {"bio": "hi"})
        mock_audit.insert_one.assert_called_once()
        payload = mock_audit.insert_one.call_args[0][0]
        self.assertEqual(payload["user_id"], 42)
        self.assertEqual(payload["action"], "profile_updated")
        self.assertIn("timestamp", payload)

    def test_create_notification_inserts_unread_document(self) -> None:
        mock_notifs = MagicMock()
        with patch("app.mongo_services.notifications", mock_notifs):
            create_notification(9, "new_message", "Hi", "Body", {"thread_id": "t1"})
        mock_notifs.insert_one.assert_called_once()
        doc = mock_notifs.insert_one.call_args[0][0]
        self.assertEqual(doc["user_id"], 9)
        self.assertFalse(doc["read"])
        self.assertEqual(doc["data"]["thread_id"], "t1")

    def test_get_endorsement_summary_groups_by_skill(self) -> None:
        mock_endorsements = MagicMock()
        mock_endorsements.find.return_value.sort.return_value = [
            {"_id": ObjectId(), "skill": "Python", "comment": "A"},
            {"_id": ObjectId(), "skill": "Python", "comment": "B"},
            {"_id": ObjectId(), "skill": "React", "comment": "C"},
        ]
        with patch("app.mongo_services.endorsements", mock_endorsements):
            summary = get_endorsement_summary(5)
        self.assertEqual(summary["total"], 3)
        self.assertEqual(summary["by_skill"], {"Python": 2, "React": 1})


class AssessmentTests(unittest.TestCase):
    def test_public_assessment_hides_correct_index(self) -> None:
        qs = get_public_assessment(1, "Backend Engineer", "backend", ["Python", "FastAPI"])
        self.assertEqual(len(qs), 3)
        for q in qs:
            self.assertNotIn("correct_index", q)
            self.assertEqual(len(q["options"]), 4)

    def test_grade_assessment_scores_accurately(self) -> None:
        full = build_role_assessment(1, "Backend Engineer", "backend", ["Python", "FastAPI"])
        correct_answers = [q["correct_index"] for q in full]
        res = grade_assessment(1, "Backend Engineer", "backend", ["Python", "FastAPI"], correct_answers)
        self.assertEqual(res["score"], 3)
        self.assertEqual(res["total"], 3)
        self.assertEqual(res["percentage"], 100)
        self.assertTrue(res["passed"])


if __name__ == "__main__":
    unittest.main()
