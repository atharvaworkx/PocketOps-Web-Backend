"""
Tests for the bugs app: create, list, filter, ticket ID format.
"""
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import BugReport


class BugReportTests(TestCase):
    def setUp(self):
        self.client.get(reverse("api-csrf"))
        self.client.post(
            reverse("api-register"),
            data={
                "first_name": "Demo",
                "last_name": "User",
                "username": "buguser",
                "email": "buguser@example.com",
                "password": "TestPass123!",
            },
            content_type="application/json",
        )
        self.user = User.objects.get(username="buguser")

    def _create_bug(self, **overrides):
        payload = {
            "title": "Login button not responding",
            "description": "Clicking the login button does nothing on Firefox.",
            "category": "AUTHENTICATION",
            "priority": "HIGH",
        }
        payload.update(overrides)
        return self.client.post(
            "/api/bugs/",
            data=payload,
            content_type="application/json",
        )

    # ------------------------------------------------------------------ tests

    def test_create_bug_persists_to_db(self):
        resp = self._create_bug()
        self.assertEqual(resp.status_code, 201, resp.json())
        data = resp.json()
        self.assertEqual(data["title"], "Login button not responding")
        self.assertEqual(data["status"], "OPEN")
        self.assertTrue(BugReport.objects.filter(title="Login button not responding").exists())

    def test_ticket_id_generated_automatically(self):
        resp = self._create_bug()
        data = resp.json()
        self.assertIn("ticket_id", data)
        self.assertTrue(data["ticket_id"].startswith("PO-"))

    def test_ticket_ids_are_sequential(self):
        id1 = self._create_bug(title="Bug 1").json()["ticket_id"]
        id2 = self._create_bug(title="Bug 2").json()["ticket_id"]
        num1 = int(id1.split("-")[-1])
        num2 = int(id2.split("-")[-1])
        self.assertEqual(num2, num1 + 1)

    def test_list_all_bugs(self):
        self._create_bug(title="Bug Alpha")
        self._create_bug(title="Bug Beta")
        resp = self.client.get("/api/bugs/")
        self.assertEqual(resp.status_code, 200)
        titles = [b["title"] for b in resp.json()]
        self.assertIn("Bug Alpha", titles)
        self.assertIn("Bug Beta", titles)

    def test_filter_by_status(self):
        self._create_bug(title="Open Bug")
        resp = self.client.get("/api/bugs/?status=OPEN")
        self.assertEqual(resp.status_code, 200)
        for bug in resp.json():
            self.assertEqual(bug["status"], "OPEN")

    def test_filter_by_priority(self):
        self._create_bug(priority="CRITICAL")
        self._create_bug(priority="LOW")
        resp = self.client.get("/api/bugs/?priority=CRITICAL")
        self.assertEqual(resp.status_code, 200)
        for bug in resp.json():
            self.assertEqual(bug["priority"], "CRITICAL")

    def test_filter_by_category(self):
        self._create_bug(category="UI")
        self._create_bug(category="API_REQUEST")
        resp = self.client.get("/api/bugs/?category=UI")
        self.assertEqual(resp.status_code, 200)
        for bug in resp.json():
            self.assertEqual(bug["category"], "UI")

    def test_retrieve_bug_by_id(self):
        bug_id = self._create_bug(title="Specific Bug").json()["id"]
        resp = self.client.get(f"/api/bugs/{bug_id}/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["title"], "Specific Bug")

    def test_bugs_isolated_between_users(self):
        self._create_bug(title="User 1 Bug")
        # Register and login as second user
        self.client.post(
            reverse("api-register"),
            data={
                "username": "buguser2",
                "email": "buguser2@example.com",
                "password": "TestPass123!",
            },
            content_type="application/json",
        )
        resp = self.client.get("/api/bugs/")
        self.assertEqual(resp.status_code, 200)
        # Second user should see 0 bugs
        self.assertEqual(len(resp.json()), 0)
