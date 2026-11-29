from rest_framework.views import APIView
from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import User
from .serializers import UserSerializer
from .permissions import IsAdmin


class ProfileView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        serializer = UserSerializer(request.user)

        return Response(serializer.data)


class UserListView(ListAPIView):

    queryset = User.objects.all().order_by("id")

    serializer_class = UserSerializer

    permission_classes = [IsAdmin]