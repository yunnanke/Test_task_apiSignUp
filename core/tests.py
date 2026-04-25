import json

from django.test import Client, TestCase

from .models import AccessRule, UserAccount


class AuthAndPermissionTests(TestCase):
    def setUp(self):
        self.client = Client()

    def login(self, email: str, password: str) -> str:
        response = self.client.post(
            "/api/auth/login/",
            data=json.dumps({"email": email, "password": password}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        return response.json()["token"]

    def test_profile_requires_authentication(self):
        response = self.client.get("/api/auth/profile/")
        self.assertEqual(response.status_code, 401)

    def test_user_sees_only_owned_products(self):
        token = self.login("user@example.com", "User123!")
        response = self.client.get("/api/resources/products/", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(response.status_code, 200)
        items = response.json()["items"]
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["owner_id"], 3)

    def test_regular_user_cannot_manage_rules(self):
        token = self.login("user@example.com", "User123!")
        response = self.client.get("/api/access/rules/", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(response.status_code, 403)

    def test_admin_can_update_access_rule(self):
        token = self.login("admin@example.com", "Admin123!")
        rule = AccessRule.objects.select_related("role", "element").get(
            role__name="manager",
            element__code="access_rules",
        )
        response = self.client.patch(
            f"/api/access/rules/{rule.id}/",
            data=json.dumps({"can_update": True}),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(response.status_code, 200)
        rule.refresh_from_db()
        self.assertTrue(rule.can_update)

    def test_soft_delete_deactivates_account(self):
        token = self.login("user@example.com", "User123!")
        response = self.client.delete("/api/auth/profile/", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(response.status_code, 200)
        user = UserAccount.objects.get(email="user@example.com")
        self.assertFalse(user.is_active)

        failed_login = self.client.post(
            "/api/auth/login/",
            data=json.dumps({"email": "user@example.com", "password": "User123!"}),
            content_type="application/json",
        )
        self.assertEqual(failed_login.status_code, 403)
