from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class AuthenticationAndPermissionsTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin_user",
            email="admin@fraudshield.local",
            password="StrongPassword123!",
            role=User.Role.ADMIN,
        )
        self.analyst = User.objects.create_user(
            username="analyst_user",
            email="analyst@fraudshield.local",
            password="StrongPassword123!",
            role=User.Role.ANALYST,
        )
        self.inactive_user = User.objects.create_user(
            username="inactive_user",
            email="inactive@fraudshield.local",
            password="StrongPassword123!",
            role=User.Role.ANALYST,
            is_active=False,
        )

    def _get_tokens(self, username, password):
        response = self.client.post(
            reverse("token_obtain_pair"),
            {"username": username, "password": password},
            format="json",
        )
        return response

    def test_jwt_obtain_and_refresh_success(self):
        response = self._get_tokens("analyst_user", "StrongPassword123!")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

        refresh_response = self.client.post(
            reverse("token_refresh"),
            {"refresh": response.data["refresh"]},
            format="json",
        )
        self.assertEqual(refresh_response.status_code, status.HTTP_200_OK)
        self.assertIn("access", refresh_response.data)

    def test_jwt_invalid_credentials_and_inactive_user_rejected(self):
        bad_pw = self._get_tokens("analyst_user", "WrongPassword!")
        self.assertEqual(bad_pw.status_code, status.HTTP_401_UNAUTHORIZED)

        inactive = self._get_tokens("inactive_user", "StrongPassword123!")
        self.assertEqual(inactive.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_profile_requires_authentication(self):
        response = self.client.get(reverse("profile"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        token = self._get_tokens("analyst_user", "StrongPassword123!").data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        authed = self.client.get(reverse("profile"))
        self.assertEqual(authed.status_code, status.HTTP_200_OK)
        self.assertEqual(authed.data["username"], "analyst_user")
        self.assertEqual(authed.data["role"], User.Role.ANALYST)

    def test_user_list_admin_only(self):
        analyst_token = self._get_tokens("analyst_user", "StrongPassword123!").data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {analyst_token}")
        forbidden = self.client.get(reverse("users"))
        self.assertEqual(forbidden.status_code, status.HTTP_403_FORBIDDEN)

        admin_token = self._get_tokens("admin_user", "StrongPassword123!").data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {admin_token}")
        allowed = self.client.get(reverse("users"))
        self.assertEqual(allowed.status_code, status.HTTP_200_OK)
        self.assertEqual(allowed.data["count"], 3)

    def test_admin_can_create_and_update_users_with_self_protection(self):
        admin_token = self._get_tokens("admin_user", "StrongPassword123!").data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {admin_token}")

        create_resp = self.client.post(
            reverse("users"),
            {
                "username": "new_analyst",
                "email": "new@fraudshield.local",
                "first_name": "New",
                "last_name": "Analyst",
                "role": User.Role.ANALYST,
                "password": "StrongPassword123!",
            },
            format="json",
        )
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        new_id = create_resp.data["id"]

        # Update role and deactivate
        patch_resp = self.client.patch(
            reverse("user-detail", kwargs={"pk": new_id}),
            {"role": User.Role.ADMIN, "is_active": False},
            format="json",
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_resp.data["role"], User.Role.ADMIN)
        self.assertFalse(patch_resp.data["is_active"])

        # Admin cannot deactivate or demote themselves
        self_deactivate = self.client.patch(
            reverse("user-detail", kwargs={"pk": self.admin.id}),
            {"is_active": False},
            format="json",
        )
        self.assertEqual(self_deactivate.status_code, status.HTTP_400_BAD_REQUEST)

        self_demote = self.client.patch(
            reverse("user-detail", kwargs={"pk": self.admin.id}),
            {"role": User.Role.ANALYST},
            format="json",
        )
        self.assertEqual(self_demote.status_code, status.HTTP_400_BAD_REQUEST)

        # Analyst cannot access user creation or update
        analyst_token = self._get_tokens("analyst_user", "StrongPassword123!").data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {analyst_token}")
        self.assertEqual(
            self.client.post(reverse("users"), {"username": "x"}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.patch(reverse("user-detail", kwargs={"pk": new_id}), {"is_active": True}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_profile_update_and_password_change(self):
        analyst_token = self._get_tokens("analyst_user", "StrongPassword123!").data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {analyst_token}")

        patch_profile = self.client.patch(
            reverse("profile"),
            {"first_name": "Updated", "last_name": "Name", "role": "ADMIN"},
            format="json",
        )
        self.assertEqual(patch_profile.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_profile.data["first_name"], "Updated")
        self.assertEqual(patch_profile.data["role"], User.Role.ANALYST)

        pw_resp = self.client.post(
            reverse("change-password"),
            {
                "current_password": "StrongPassword123!",
                "new_password": "AnotherStrongPassword456!",
            },
            format="json",
        )
        self.assertEqual(pw_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(
            self._get_tokens("analyst_user", "AnotherStrongPassword456!").status_code,
            status.HTTP_200_OK,
        )

    def test_openapi_schema_and_health_endpoints(self):
        health = self.client.get("/api/health/")
        self.assertEqual(health.status_code, status.HTTP_200_OK)
        self.assertEqual(health.data["status"], "ok")

        schema = self.client.get(reverse("schema"))
        self.assertEqual(schema.status_code, status.HTTP_200_OK)
        docs = self.client.get(reverse("swagger-ui"))
        self.assertEqual(docs.status_code, status.HTTP_200_OK)
