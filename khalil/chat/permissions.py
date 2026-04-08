from rest_framework.permissions import SAFE_METHODS, BasePermission, IsAuthenticated
from rest_framework.request import Request  
from .models import *

class ReadOnly(BasePermission):
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS


class CanCreateGroup(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        
        if request.data.get('type') == 'course group':
            return request.user.role == 'cu'
        
        return bool(request.user and request.user.is_authenticated)


class IsGroupChatOwner(BasePermission):
    # what if created by is null?
    def has_object_permission(self, request, view, obj):
        return request.user == obj.created_by
    

class IsGroupChatMember(BasePermission):
    def has_permission(self, request: Request, view):
        return GroupMember.objects.filter(user = request.user, chat = view.kwargs.get('pk')).exists()
    

class IsPrivateChatMember(BasePermission):
    def has_permission(self, request, view):
        chat = PrivateChat.objects.get(pk = view.kwargs.get('pk'))
        return chat.first_side == request.user or chat.second_side == request.user