import logging

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User
from .permissions import IsAdmin
from .serializers import (
    AdminUserCreateSerializer,
    AdminUserUpdateSerializer,
    ChangePasswordSerializer,
    ProfileUpdateSerializer,
    UserSerializer,
)

audit_logger = logging.getLogger("fraudshield.audit")


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: UserSerializer})
    def get(self, request):
        return Response(UserSerializer(request.user).data)

    @extend_schema(request=ProfileUpdateSerializer, responses={200: UserSerializer})
    def patch(self, request):
        serializer = ProfileUpdateSerializer(
            request.user,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(request.user).data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=ChangePasswordSerializer, responses={200: dict})
    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        audit_logger.info("Password changed for user=%s", request.user.username)
        return Response({"detail": "Password updated successfully."}, status=status.HTTP_200_OK)


class UserListCreateView(ListCreateAPIView):
    queryset = User.objects.all().order_by("id")
    permission_classes = [IsAdmin]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return AdminUserCreateSerializer
        return UserSerializer

    def perform_create(self, serializer):
        created_user = serializer.save()
        audit_logger.info(
            "Admin %s created user=%s role=%s active=%s",
            self.request.user.username,
            created_user.username,
            created_user.role,
            created_user.is_active,
        )


class UserDetailUpdateView(RetrieveUpdateAPIView):
    queryset = User.objects.all()
    permission_classes = [IsAdmin]
    http_method_names = ["get", "patch", "head", "options"]

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return AdminUserUpdateSerializer
        return UserSerializer

    def perform_update(self, serializer):
        target_user = self.get_object()
        new_is_active = serializer.validated_data.get("is_active", target_user.is_active)
        new_role = serializer.validated_data.get("role", target_user.role)

        if target_user.id == self.request.user.id:
            if new_is_active is False:
                raise ValidationError({"is_active": "Administrators cannot deactivate their own account."})
            if new_role != User.Role.ADMIN:
                raise ValidationError({"role": "Administrators cannot remove their own ADMIN role."})

        updated_user = serializer.save()
        audit_logger.info(
            "Admin %s updated user=%s role=%s active=%s",
            self.request.user.username,
            updated_user.username,
            updated_user.role,
            updated_user.is_active,
        )
