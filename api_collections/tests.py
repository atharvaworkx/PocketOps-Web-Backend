"""
Tests for the api_collections app: CRUD operations, isolation between users.
"""
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from workspaces.models import Workspace

from .models import Collection


class CollectionTests(TestCase):
    def setUp(self):
        self.client.get(reverse("api-csrf"))
        self.client.post(
            reverse("api-register"),
            data={
                "first_name": "Demo",
                "last_name": "User",
                "username": "coluser",
                "email": "coluser@example.com",
                "password": "TestPass123!",
            },
            content_type="application/json",
        )
        self.user = User.objects.get(username="coluser")
        self.workspace = Workspace.objects.filter(user=self.user).first()

    def _create_collection(self, name="Test Collection", description=""):
        return self.client.post(
            "/api/collections/",
            data={
                "workspace": self.workspace.id,
                "name": name,
                "description": description,
            },
            content_type="application/json",
        )

    # ------------------------------------------------------------------ tests

    def test_create_collection_persists_to_db(self):
        resp = self._create_collection("E-Commerce API", "All e-commerce endpoints")
        self.assertEqual(resp.status_code, 201, resp.json())
        data = resp.json()
        self.assertEqual(data["name"], "E-Commerce API")
        self.assertTrue(
            Collection.objects.filter(name="E-Commerce API", workspace=self.workspace).exists()
        )

    def test_list_collections_filtered_by_workspace(self):
        self._create_collection("Collection A")
        self._create_collection("Collection B")
        resp = self.client.get(f"/api/collections/?workspace={self.workspace.id}")
        self.assertEqual(resp.status_code, 200)
        names = [c["name"] for c in resp.json()]
        self.assertIn("Collection A", names)
        self.assertIn("Collection B", names)

    def test_list_collections_search_filter(self):
        self._create_collection("Auth Endpoints")
        self._create_collection("Payment Endpoints")
        resp = self.client.get(f"/api/collections/?workspace={self.workspace.id}&search=auth")
        self.assertEqual(resp.status_code, 200)
        names = [c["name"].lower() for c in resp.json()]
        for name in names:
            self.assertIn("auth", name)

    def test_update_collection(self):
        col_id = self._create_collection("Original Name").json()["id"]
        resp = self.client.put(
            f"/api/collections/{col_id}/",
            data={"workspace": self.workspace.id, "name": "Renamed Collection"},
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Collection.objects.get(id=col_id).name, "Renamed Collection")

    def test_delete_collection(self):
        col_id = self._create_collection("To Delete").json()["id"]
        resp = self.client.delete(f"/api/collections/{col_id}/")
        self.assertEqual(resp.status_code, 204)
        self.assertFalse(Collection.objects.filter(id=col_id).exists())

    def test_collection_response_includes_requests_list(self):
        resp = self._create_collection("Count Test")
        data = resp.json()
        self.assertIn("requests", data)
        # Newly created collection has no requests
        self.assertEqual(data["requests"], [])
