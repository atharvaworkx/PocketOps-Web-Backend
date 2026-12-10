"""
Tests for the api_requests app: save request, execute, history creation.
"""
from unittest.mock import MagicMock, patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from api_collections.models import Collection
from history.models import RequestHistory
from workspaces.models import Workspace

from .models import ApiRequest


class ApiRequestTests(TestCase):
    def setUp(self):
        self.client.get(reverse("api-csrf"))
        self.client.post(
            reverse("api-register"),
            data={
                "first_name": "Demo",
                "last_name": "User",
                "username": "requser",
                "email": "requser@example.com",
                "password": "TestPass123!",
            },
            content_type="application/json",
        )
        self.user = User.objects.get(username="requser")
        self.workspace = Workspace.objects.filter(user=self.user).first()
        # Create a collection for testing
        self.collection = Collection.objects.create(
            user=self.user,
            workspace=self.workspace,
            name="Test Collection",
        )

    def _create_request(self, **overrides):
        payload = {
            "collection": self.collection.id,
            "name": "Get Users",
            "method": "GET",
            "url": "https://jsonplaceholder.typicode.com/users",
            "query_params": [],
            "headers": [],
            "auth_type": "none",
            "auth_config": {},
            "body_type": "none",
            "body_content": "",
        }
        payload.update(overrides)
        return self.client.post(
            "/api/requests/",
            data=payload,
            content_type="application/json",
        )

    # ------------------------------------------------------------------ tests

    def test_create_request_persists_to_db(self):
        resp = self._create_request()
        self.assertEqual(resp.status_code, 201, resp.json())
        data = resp.json()
        self.assertEqual(data["name"], "Get Users")
        self.assertEqual(data["method"], "GET")
        self.assertTrue(
            ApiRequest.objects.filter(name="Get Users", user=self.user).exists()
        )

    def test_list_requests_by_collection(self):
        self._create_request(name="Request One")
        self._create_request(name="Request Two")
        resp = self.client.get(f"/api/requests/?collection={self.collection.id}")
        self.assertEqual(resp.status_code, 200)
        names = [r["name"] for r in resp.json()]
        self.assertIn("Request One", names)
        self.assertIn("Request Two", names)

    def test_update_request(self):
        req_id = self._create_request().json()["id"]
        resp = self.client.put(
            f"/api/requests/{req_id}/",
            data={
                "collection": self.collection.id,
                "name": "Updated Request",
                "method": "POST",
                "url": "https://jsonplaceholder.typicode.com/posts",
                "query_params": [],
                "headers": [],
                "auth_type": "none",
                "auth_config": {},
                "body_type": "json",
                "body_content": '{"title": "foo"}',
            },
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        req = ApiRequest.objects.get(id=req_id)
        self.assertEqual(req.name, "Updated Request")
        self.assertEqual(req.method, "POST")

    def test_delete_request(self):
        req_id = self._create_request().json()["id"]
        resp = self.client.delete(f"/api/requests/{req_id}/")
        self.assertEqual(resp.status_code, 204)
        self.assertFalse(ApiRequest.objects.filter(id=req_id).exists())

    def test_execute_request_with_mock_response(self):
        """Execute endpoint calls the HTTP executor and stores history."""
        mock_response = {
            "resolved_url": "https://jsonplaceholder.typicode.com/users",
            "status_code": 200,
            "status_text": "OK",
            "execution_time_ms": 142,
            "response_size_bytes": 512,
            "response_headers": {"Content-Type": "application/json"},
            "response_body": '[{"id": 1, "name": "Leanne Graham"}]',
            "is_json": True,
            "error_message": "",
        }
        with patch("api_requests.views.execute_http_request", return_value=mock_response):
            resp = self.client.post(
                "/api/requests/execute/",
                data={
                    "workspace": self.workspace.id,
                    "method": "GET",
                    "url": "https://jsonplaceholder.typicode.com/users",
                    "query_params": [],
                    "headers": [],
                    "auth_type": "none",
                    "auth_config": {},
                    "body_type": "none",
                    "body_content": "",
                },
                content_type="application/json",
            )
        self.assertEqual(resp.status_code, 200, resp.json())
        data = resp.json()
        self.assertEqual(data["status_code"], 200)
        self.assertIn("Leanne Graham", data["response_body"])
        # History record must be created in DB
        self.assertEqual(
            RequestHistory.objects.filter(user=self.user, workspace=self.workspace).count(), 1
        )
        history = RequestHistory.objects.get(user=self.user, workspace=self.workspace)
        self.assertEqual(history.method, "GET")
        self.assertEqual(history.status_code, 200)

    def test_execute_request_missing_url_returns_400(self):
        resp = self.client.post(
            "/api/requests/execute/",
            data={
                "workspace": self.workspace.id,
                "method": "GET",
                "url": "",
                "query_params": [],
                "headers": [],
                "auth_type": "none",
                "body_type": "none",
                "body_content": "",
            },
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 400)

    def test_execute_request_invalid_json_body_returns_400(self):
        resp = self.client.post(
            "/api/requests/execute/",
            data={
                "workspace": self.workspace.id,
                "method": "POST",
                "url": "https://jsonplaceholder.typicode.com/posts",
                "query_params": [],
                "headers": [],
                "auth_type": "none",
                "body_type": "json",
                "body_content": "{invalid json}",
            },
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 400)

    def test_request_collection_name_in_response(self):
        resp = self._create_request()
        data = resp.json()
        self.assertIn("collection_name", data)
        self.assertEqual(data["collection_name"], "Test Collection")
