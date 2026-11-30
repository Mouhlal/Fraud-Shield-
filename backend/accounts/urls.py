from django.urls import path

from .views import (
    ChangePasswordView,
    ProfileView,
    UserDetailUpdateView,
    UserListCreateView,
)

urlpatterns = [
    path("me/", ProfileView.as_view(), name="profile"),
    path("change-password/", ChangePasswordView.as_view(), name="change-password"),
    path("users/", UserListCreateView.as_view(), name="users"),
    path("users/<int:pk>/", UserDetailUpdateView.as_view(), name="user-detail"),
]
