"""
Tests for workspaces API: CRUD, switch, dashboard endpoint.
"""
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Workspace


class WorkspaceTests(TestCase):
    def setUp(self):
        self.client.get(reverse("api-csrf"))
        # Register and log in a demo user
        self.client.post(
            reverse("api-register"),
            data={
                "first_name": "Demo",
                "last_name": "User",
                "username": "wsuser",
                "email": "wsuser@example.com",
                "password": "TestPass123!",
            },
            content_type="application/json",
        )
        self.user = User.objects.get(username="wsuser")

    def _workspace_list(self):
        return self.client.get("/api/workspaces/")

    def _create_workspace(self, name="Test WS", description="A test workspace"):
        return self.client.post(
            "/api/workspaces/",
            data={"name": name, "description": description},
            content_type="application/json",
        )

    # ------------------------------------------------------------------ tests

    def test_list_workspaces_always_returns_at_least_one(self):
        resp = self._workspace_list()
        self.assertEqual(resp.status_code, 200)
        workspaces = resp.json()
        self.assertGreaterEqual(len(workspaces), 1)

    def test_create_workspace_persists_to_db(self):
        resp = self._create_workspace("My API Suite", "Testing suite for MCA project")
        self.assertEqual(resp.status_code, 201, resp.json())
        data = resp.json()
        self.assertEqual(data["name"], "My API Suite")
        self.assertTrue(Workspace.objects.filter(name="My API Suite", user=self.user).exists())

    def test_workspace_has_collection_and_environment_counts(self):
        resp = self._workspace_list()
        ws = resp.json()[0]
        self.assertIn("collection_count", ws)
        self.assertIn("environment_count", ws)

    def test_update_workspace_name(self):
        resp = self._create_workspace("Original Name")
        ws_id = resp.json()["id"]
        resp = self.client.put(
            f"/api/workspaces/{ws_id}/",
            data={"name": "Renamed Workspace", "description": "Updated desc"},
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["name"], "Renamed Workspace")
        self.assertEqual(Workspace.objects.get(id=ws_id).name, "Renamed Workspace")

    def test_cannot_delete_last_workspace(self):
        workspaces = self._workspace_list().json()
        # Delete all but the last one
        for ws in workspaces[:-1]:
            self.client.delete(f"/api/workspaces/{ws['id']}/")
        # Try to delete the last one
        last_id = workspaces[-1]["id"]
        resp = self.client.delete(f"/api/workspaces/{last_id}/")
        self.assertEqual(resp.status_code, 400)
        self.assertIn("detail", resp.json())

    def test_delete_non_last_workspace_succeeds(self):
        self._create_workspace("Workspace Alpha")
        self._create_workspace("Workspace Beta")
        workspaces = self._workspace_list().json()
        self.assertGreaterEqual(len(workspaces), 2)
        resp = self.client.delete(f"/api/workspaces/{workspaces[0]['id']}/")
        self.assertEqual(resp.status_code, 204)

    def test_dashboard_endpoint_returns_stats_and_data(self):
        ws_id = self._workspace_list().json()[0]["id"]
        resp = self.client.get(f"/api/workspaces/{ws_id}/dashboard/")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("stats", data)
        self.assertIn("workspace", data)
        self.assertIn("recent_requests", data)
        self.assertIn("recent_activity", data)
        self.assertIn("recent_bugs", data)
        stats = data["stats"]
        self.assertIn("total_collections", stats)
        self.assertIn("total_requests", stats)
        self.assertIn("total_history", stats)
        self.assertIn("open_bugs", stats)

    def test_workspaces_isolated_between_users(self):
        # Register second user
        self.client.post(
            reverse("api-register"),
            data={
                "username": "otheruser",
                "email": "other@example.com",
                "password": "TestPass123!",
            },
            content_type="application/json",
        )
        # Workspaces returned should only be for otheruser, not wsuser
        resp = self._workspace_list()
        ws_ids = [w["id"] for w in resp.json()]
        for ws_id in ws_ids:
            ws = Workspace.objects.get(id=ws_id)
            self.assertEqual(ws.user.username, "otheruser")
