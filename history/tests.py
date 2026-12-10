"""
Tests for the history app: list, filter, clear.
"""
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from workspaces.models import Workspace

from .models import RequestHistory


class RequestHistoryTests(TestCase):
    def setUp(self):
        self.client.get(reverse("api-csrf"))
        self.client.post(
            reverse("api-register"),
            data={
                "first_name": "Demo",
                "last_name": "User",
                "username": "histuser",
                "email": "histuser@example.com",
                "password": "TestPass123!",
            },
            content_type="application/json",
        )
        self.user = User.objects.get(username="histuser")
        self.workspace = Workspace.objects.filter(user=self.user).first()

    def _add_history(self, method="GET", url="https://api.example.com/users", status_code=200):
        return RequestHistory.objects.create(
            user=self.user,
            workspace=self.workspace,
            method=method,
            url=url,
            resolved_url=url,
            status_code=status_code,
            status_text="OK" if status_code == 200 else "Not Found",
            execution_time_ms=120,
            response_size_bytes=256,
        )

    # ------------------------------------------------------------------ tests

    def test_history_list_returns_entries(self):
        self._add_history()
        self._add_history(method="POST", url="https://api.example.com/posts")
        resp = self.client.get(f"/api/history/?workspace={self.workspace.id}")
        self.assertEqual(resp.status_code, 200)
        self.assertGreaterEqual(len(resp.json()), 2)

    def test_filter_history_by_method(self):
        self._add_history(method="GET")
        self._add_history(method="POST")
        resp = self.client.get(f"/api/history/?workspace={self.workspace.id}&method=GET")
        self.assertEqual(resp.status_code, 200)
        for entry in resp.json():
            self.assertEqual(entry["method"], "GET")

    def test_filter_history_by_status_group(self):
        self._add_history(status_code=200)
        self._add_history(status_code=404)
        resp = self.client.get(f"/api/history/?workspace={self.workspace.id}&status=2xx")
        self.assertEqual(resp.status_code, 200)
        for entry in resp.json():
            self.assertGreaterEqual(entry["status_code"], 200)
            self.assertLess(entry["status_code"], 300)

    def test_filter_history_by_url_search(self):
        self._add_history(url="https://api.example.com/users")
        self._add_history(url="https://payments.example.com/invoice")
        resp = self.client.get(f"/api/history/?workspace={self.workspace.id}&search=payments")
        self.assertEqual(resp.status_code, 200)
        for entry in resp.json():
            self.assertIn("payments", entry["url"])

    def test_retrieve_history_entry_by_id(self):
        entry = self._add_history()
        resp = self.client.get(f"/api/history/{entry.id}/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["id"], entry.id)

    def test_clear_all_history(self):
        self._add_history()
        self._add_history()
        resp = self.client.delete(
            f"/api/history/clear/?workspace={self.workspace.id}"
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn("deleted", resp.json())
        self.assertEqual(
            RequestHistory.objects.filter(user=self.user, workspace=self.workspace).count(), 0
        )

    def test_history_isolated_between_users(self):
        self._add_history()
        # Register second user
        self.client.post(
            reverse("api-register"),
            data={
                "username": "histuser2",
                "email": "histuser2@example.com",
                "password": "TestPass123!",
            },
            content_type="application/json",
        )
        second_user = User.objects.get(username="histuser2")
        second_ws = Workspace.objects.filter(user=second_user).first()
        # Second user has no history in their workspace
        resp = self.client.get(f"/api/history/?workspace={second_ws.id}")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.json()), 0)
