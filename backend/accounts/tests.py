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
