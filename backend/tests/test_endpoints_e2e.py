import os
import sys
import unittest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import numpy as np

os.environ["JWT_SECRET_KEY"] = "focused-auth-test-secret-0123456789"
if "sentence_transformers" not in sys.modules:
    sys.modules["sentence_transformers"] = MagicMock()

from app.main import (
    apply,
    get_role_assessment,
    platform_insights,
    read_public_profile,
    roles,
    search_profiles,
)
from app.models import ApplicationRequest, UserSummary


class _FakeCursor:
    def __init__(self, handler):
        self._handler = handler
        self._result = None

    def execute(self, sql, params=None):
        self._result = self._handler(sql, params)

    def fetchone(self):
        if isinstance(self._result, list):
            return self._result[0] if self._result else None
        return self._result

    def fetchall(self):
        if isinstance(self._result, list):
            return self._result
        return [] if self._result is None else [self._result]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class _FakeConn:
    def __init__(self, handler):
        self._handler = handler

    def cursor(self):
        return _FakeCursor(self._handler)

    def commit(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class EndToEndComponentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.user = UserSummary(
            user_id=10,
            full_name="Applicant User",
            email="app@example.com",
            availability_hours=12,
            experience_years=2.0,
        )

    def test_semantic_role_search_ranks_descending(self) -> None:
        roles_rows = [
            {
                "role_id": 1,
                "title": "UX Designer",
                "role_type": "design",
                "slots_total": 2,
                "slots_filled": 0,
                "min_experience": 1.0,
                "status": "open",
                "project_id": 1,
                "project_name": "Campus App",
                "project_type": "lab",
                "skills": ["Figma", "UI/UX"],
            },
            {
                "role_id": 2,
                "title": "Backend Engineer",
                "role_type": "backend",
                "slots_total": 2,
                "slots_filled": 0,
                "min_experience": 1.0,
                "status": "open",
                "project_id": 2,
                "project_name": "API Core",
                "project_type": "startup",
                "skills": ["Python", "FastAPI", "PostgreSQL"],
            },
        ]

        def handler(sql, params=None):
            if "FROM project_roles r" in sql:
                return roles_rows
            return []

        mock_contexts = MagicMock()
        mock_contexts.find.return_value = []
        fake_vecs = np.array([[1.0, 0.0], [0.1, 0.9], [0.95, 0.05]], dtype=np.float32)

        with (
            patch("app.main.pg_conn", return_value=_FakeConn(handler)),
            patch("app.main.contexts", mock_contexts),
            patch("app.main.embed", return_value=fake_vecs),
        ):
            data = roles(search="backend pipeline")

        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["title"], "Backend Engineer")
        self.assertGreater(data[0]["search_score"], 0.7)

    def test_people_search_finds_by_name_and_text(self) -> None:
        def handler(sql, params=None):
            if "full_name ILIKE" in sql or "user_id = ANY" in sql:
                return [
                    {
                        "user_id": 1,
                        "full_name": "Avery Chen",
                        "availability_hours": 15,
                        "experience_years": 3.0,
                    }
                ]
            return []

        mock_profiles = MagicMock()
        mock_profiles.find.return_value = [
            {
                "user_id": 1,
                "bio": "Frontend developer",
                "skills_text": ["React", "TypeScript"],
                "projects": ["Campus app"],
            }
        ]

        with (
            patch("app.main.pg_conn", return_value=_FakeConn(handler)),
            patch("app.main.search_profiles_text", return_value=[]),
            patch("app.main.profiles", mock_profiles),
        ):
            hits = search_profiles(q="Avery", _=self.user)

        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["full_name"], "Avery Chen")

    def test_assessment_and_application_grades_and_notifies_both_parties(self) -> None:
        def handler(sql, params=None):
            if "SELECT r.role_id, r.title, r.role_type, r.status" in sql:
                return {
                    "role_id": 2,
                    "title": "Backend Engineer",
                    "role_type": "backend",
                    "status": "open",
                    "slots_filled": 0,
                    "slots_total": 2,
                    "project_name": "API Core",
                    "owner_id": 1,
                    "skills": ["Python", "FastAPI"],
                }
            if "SELECT r.role_id, r.title, r.role_type" in sql:
                return {
                    "role_id": 2,
                    "title": "Backend Engineer",
                    "role_type": "backend",
                    "skills": ["Python", "FastAPI"],
                }
            if "FOR UPDATE" in sql:
                return {
                    "role_id": 2,
                    "status": "open",
                    "slots_filled": 0,
                    "slots_total": 2,
                }
            if "SELECT 1 FROM applications" in sql:
                return None
            if "INSERT INTO applications" in sql:
                return {
                    "application_id": 99,
                    "user_id": 10,
                    "role_id": 2,
                    "status": "pending",
                    "applied_at": datetime(2026, 12, 1, tzinfo=timezone.utc),
                }
            return []

        mock_assessments = MagicMock()
        mock_notifs = []

        def capture_notif(user_id, notif_type, title, body, data=None):
            mock_notifs.append((user_id, notif_type, title, body))

        with (
            patch("app.main.pg_conn", return_value=_FakeConn(handler)),
            patch("app.main.role_assessments", mock_assessments),
            patch("app.main.create_notification", side_effect=capture_notif),
        ):
            quiz = get_role_assessment(2, _=self.user)
            self.assertEqual(len(quiz["questions"]), 3)
            res = apply(
                ApplicationRequest(role_id=2, assessment_answers=[0, 1, 1]),
                current_user=self.user,
            )

        self.assertEqual(res["status"], "success")
        self.assertEqual(res["assessment"]["score"], 3)
        self.assertEqual(res["assessment"]["percentage"], 100)
        mock_assessments.update_one.assert_called_once()
        self.assertEqual(len(mock_notifs), 2)
        self.assertEqual({n[0] for n in mock_notifs}, {1, 10})

    def test_platform_insights_and_public_profile(self) -> None:
        def handler(sql, params=None):
            if "demand_count" in sql:
                return [{"skill": "python", "demand_count": 5}]
            if "total_applications" in sql:
                return {
                    "total_applications": 10,
                    "pending": 4,
                    "accepted": 4,
                    "rejected": 1,
                    "withdrawn": 1,
                }
            if "profile_visible" in sql:
                return {
                    "user_id": 1,
                    "full_name": "Avery Chen",
                    "experience_years": 3.0,
                    "profile_visible": True,
                    "created_at": datetime(2026, 12, 1, tzinfo=timezone.utc),
                }
            if "FROM user_skills us" in sql:
                return [{"canonical_name": "React"}]
            return []

        mock_profiles = MagicMock()
        mock_profiles.find_one.return_value = {"bio": "Frontend", "projects": ["App"]}

        with (
            patch("app.main.pg_conn", return_value=_FakeConn(handler)),
            patch("app.main.get_skill_distribution", return_value=[{"skill": "python", "count": 40}]),
            patch("app.main.get_profile_completeness_distribution", return_value=[]),
            patch("app.main.get_embedding_coverage", return_value={"total_profiles": 250, "with_embedding": 250, "coverage_pct": 100.0}),
            patch("app.main.profiles", mock_profiles),
            patch("app.main.get_endorsement_summary", return_value={"total": 1, "by_skill": {"React": 1}, "endorsements": []}),
        ):
            insights = platform_insights(_=self.user)
            pub = read_public_profile(1)

        self.assertEqual(insights["embedding_coverage"]["coverage_pct"], 100.0)
        self.assertEqual(insights["skill_demand_gap"][0]["demand"], 5)
        self.assertEqual(pub["full_name"], "Avery Chen")
        self.assertNotIn("email", pub)


if __name__ == "__main__":
    unittest.main()
