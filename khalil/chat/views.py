from .models import *
from .serializers import *
from rest_framework import generics
from rest_framework.permissions import IsAdminUser, SAFE_METHODS, BasePermission, IsAuthenticated

# All views are not completed (Created just for testing)
class ReadOnly(BasePermission):
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS
    
class Group(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated | ReadOnly]
    queryset = GroupChat.objects.all()
    serializer_class = GroupSerializer


class PrivateChatListCreate(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated | ReadOnly]
    queryset = PrivateChat.objects.all()
    serializer_class = PrivateChatSerializer
