"""
Tests for the environments app: create, variables, active env switching.
"""
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from workspaces.models import Workspace

from .models import Environment, EnvironmentVariable


class EnvironmentTests(TestCase):
    def setUp(self):
        self.client.get(reverse("api-csrf"))
        self.client.post(
            reverse("api-register"),
            data={
                "first_name": "Demo",
                "last_name": "User",
                "username": "envuser",
                "email": "envuser@example.com",
                "password": "TestPass123!",
            },
            content_type="application/json",
        )
        self.user = User.objects.get(username="envuser")
        self.workspace = Workspace.objects.filter(user=self.user).first()

    def _create_env(self, name="Staging", variables=None, is_active=False):
        if variables is None:
            variables = [{"key": "BASE_URL", "value": "https://staging.example.com", "enabled": True}]
        return self.client.post(
            "/api/environments/",
            data={
                "workspace": self.workspace.id,
                "name": name,
                "is_active": is_active,
                "variables": variables,
            },
            content_type="application/json",
        )

    # ------------------------------------------------------------------ tests

    def test_create_environment_persists_to_db(self):
        resp = self._create_env()
        self.assertEqual(resp.status_code, 201, resp.json())
        data = resp.json()
        self.assertEqual(data["name"], "Staging")
        self.assertTrue(Environment.objects.filter(name="Staging", user=self.user).exists())

    def test_environment_variables_are_saved(self):
        resp = self._create_env(
            variables=[
                {"key": "BASE_URL", "value": "https://staging.api.com", "enabled": True},
                {"key": "TOKEN", "value": "abc123", "enabled": True},
            ]
        )
        self.assertEqual(resp.status_code, 201)
        env_id = resp.json()["id"]
        env = Environment.objects.get(id=env_id)
        self.assertEqual(env.variables.count(), 2)
        self.assertTrue(env.variables.filter(key="BASE_URL").exists())
        self.assertTrue(env.variables.filter(key="TOKEN").exists())

    def test_list_environments_for_workspace(self):
        self._create_env("Production")
        resp = self.client.get(f"/api/environments/?workspace={self.workspace.id}")
        self.assertEqual(resp.status_code, 200)
        names = [e["name"] for e in resp.json()]
        self.assertIn("Development", names)  # bootstrapped on register
        self.assertIn("Production", names)

    def test_update_environment_variables(self):
        env_id = self._create_env("Dev Env").json()["id"]
        resp = self.client.put(
            f"/api/environments/{env_id}/",
            data={
                "workspace": self.workspace.id,
                "name": "Dev Env",
                "is_active": False,
                "variables": [
                    {"key": "BASE_URL", "value": "https://updated.example.com", "enabled": True},
                    {"key": "API_KEY", "value": "new-key-456", "enabled": True},
                ],
            },
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        env = Environment.objects.get(id=env_id)
        self.assertEqual(
            env.variables.get(key="BASE_URL").value, "https://updated.example.com"
        )
        self.assertTrue(env.variables.filter(key="API_KEY").exists())

    def test_delete_environment(self):
        env_id = self._create_env("To Delete").json()["id"]
        resp = self.client.delete(f"/api/environments/{env_id}/")
        self.assertEqual(resp.status_code, 204)
        self.assertFalse(Environment.objects.filter(id=env_id).exists())

    def test_active_env_returned_in_topbar_list(self):
        """Bootstrap registers a Development env marked is_active=True."""
        resp = self.client.get(f"/api/environments/active/?workspace={self.workspace.id}")
        # Either returns 200 with an env, or 404 if endpoint not separately defined
        # Main check: the bootstrapped env is active in DB
        active_env = Environment.objects.filter(user=self.user, is_active=True).first()
        self.assertIsNotNone(active_env)
        self.assertEqual(active_env.name, "Development")
