"""
Tests for the accounts app: register, login, logout, me, change-password.
"""
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from environments.models import Environment
from workspaces.models import Workspace


class AuthTests(TestCase):
    def setUp(self):
        self.client.get(reverse("api-csrf"))  # prime CSRF cookie

    # ------------------------------------------------------------------ helpers
    def _register(self, **kwargs):
        payload = {
            "first_name": "Demo",
            "last_name": "User",
            "username": "demouser",
            "email": "demo@example.com",
            "password": "TestPass123!",
        }
        payload.update(kwargs)
        return self.client.post(
            reverse("api-register"),
            data=payload,
            content_type="application/json",
        )

    def _login(self, email="demo@example.com", password="TestPass123!"):
        return self.client.post(
            reverse("api-login"),
            data={"email": email, "password": password},
            content_type="application/json",
        )

    # ------------------------------------------------------------------ tests

    def test_csrf_endpoint_returns_token(self):
        resp = self.client.get(reverse("api-csrf"))
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("csrfToken", data)
        self.assertTrue(len(data["csrfToken"]) > 0)

    def test_register_creates_user_workspace_and_environment(self):
        resp = self._register()
        self.assertEqual(resp.status_code, 201, resp.json())
        data = resp.json()

        # Response shape
        self.assertIn("user", data)
        self.assertEqual(data["user"]["username"], "demouser")

        # User persisted in DB
        user = User.objects.get(username="demouser")
        self.assertEqual(user.email, "demo@example.com")

        # Bootstrap workspace and environment created
        ws = Workspace.objects.filter(user=user)
        self.assertEqual(ws.count(), 1)
        env = Environment.objects.filter(user=user)
        self.assertEqual(env.count(), 1)
        self.assertTrue(env.first().is_active)
        self.assertEqual(env.first().variables.filter(key="BASE_URL").count(), 1)

    def test_register_duplicate_username_fails(self):
        self._register()
        resp = self._register()
        self.assertEqual(resp.status_code, 400)
        self.assertIn("errors", resp.json())

    def test_register_missing_fields_fails(self):
        resp = self.client.post(
            reverse("api-register"),
            data={"username": "x"},
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 400)

    def test_login_with_email_succeeds(self):
        self._register()
        self.client.logout()
        resp = self._login()
        self.assertEqual(resp.status_code, 200)
        self.assertIn("user", resp.json())

    def test_login_with_username_succeeds(self):
        self._register()
        self.client.logout()
        resp = self._login(email="demouser", password="TestPass123!")
        self.assertEqual(resp.status_code, 200)

    def test_login_wrong_password_fails(self):
        self._register()
        self.client.logout()
        resp = self._login(password="wrongpassword")
        self.assertEqual(resp.status_code, 401)
        self.assertIn("detail", resp.json())

    def test_me_returns_current_user(self):
        self._register()
        resp = self.client.get(reverse("api-me"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["username"], "demouser")

    def test_me_unauthenticated_redirects(self):
        resp = self.client.get(reverse("api-me"))
        # 403 when not logged in (session auth)
        self.assertIn(resp.status_code, [401, 403])

    def test_logout_ends_session(self):
        self._register()
        resp = self.client.post(reverse("api-logout"))
        self.assertEqual(resp.status_code, 200)
        # After logout, /me/ should be forbidden
        resp = self.client.get(reverse("api-me"))
        self.assertIn(resp.status_code, [401, 403])

    def test_change_password(self):
        self._register()
        resp = self.client.post(
            reverse("api-change-password"),
            data={"current_password": "TestPass123!", "new_password": "NewPass456!"},
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        # Old password no longer works
        self.client.logout()
        resp = self._login(password="TestPass123!")
        self.assertEqual(resp.status_code, 401)
        # New password works
        resp = self._login(password="NewPass456!")
        self.assertEqual(resp.status_code, 200)

    def test_update_profile(self):
        self._register()
        resp = self.client.put(
            reverse("api-me"),
            data={"first_name": "Updated", "last_name": "Name", "email": "new@example.com"},
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        user = User.objects.get(username="demouser")
        self.assertEqual(user.first_name, "Updated")
        self.assertEqual(user.email, "new@example.com")
