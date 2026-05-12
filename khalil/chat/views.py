from .models import *
from .permissions import *
from .serializers import *
from course_api.models import Course, CourseChatGroup
from django.shortcuts import get_object_or_404
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status


def notify_chat_user_new_room(user_id, room_type, room_id):
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f'user_{user_id}',
        {
            'type': 'chat.new_room',
            'room_type': room_type,
            'room_id': room_id,
        }
    )


class GroupChatListCreate(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated & CanCreateGroup | ReadOnly]
    queryset = GroupChat.objects.select_related('settings').filter(settings__is_closed_enroll = False)
    serializer_class = GroupChatSerializer
    
    def post(self, request: Request, *args, **kwargs):
        # request.data['created_by'] = request.user.id
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        group = serializer.save(created_by=request.user)
        headers = self.get_success_headers(serializer.data)
        GroupSettings.objects.create(group = group)
        GroupMember.objects.create(user = request.user, chat = group, role = 'group admin')
        
        if group.type == 'course group':
            course_id = request.data.get('course')
            if not course_id:
                group.delete()  # Rollback
                return Response(
                    {"error": "course is required for course groups"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            try:
                course = Course.objects.get(id=course_id)
            except Course.DoesNotExist:
                group.delete()  # Rollback
                return Response(
                    {"error": "Course not found"},
                    status=status.HTTP_404_NOT_FOUND
                )
            CourseChatGroup.objects.create(course=course, chat=group)

        notify_chat_user_new_room(request.user.id, 'group', group.id)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)


class GroupChatSearch(generics.ListAPIView):
    serializer_class = GroupChatSerializer

    def get_queryset(self):
        query = self.request.query_params.get('group_name', '')
        user = self.request.user
        if query:
            return GroupChat.objects.filter(group_name__icontains=query,)
        return GroupChat.objects.none()



class GroupChatRetrieveDelete(generics.RetrieveDestroyAPIView):
    permission_classes = [IsAuthenticated & IsGroupChatOwner | ReadOnly]
    queryset = GroupChat.objects.all()
    serializer_class = GroupChatSerializer



class GroupChatUpdate(generics.UpdateAPIView):
    permission_classes = [IsAuthenticated & IsGroupChatOwner]
    queryset = GroupChat.objects.all()
    serializer_class = GroupChatUpdateSerializer



class GroupMessageList(generics.ListAPIView):
    permission_classes = [IsAuthenticated & IsGroupChatMember]
    serializer_class = GroupMessageSerializer

    def get(self, request: Request, *args, **kwargs):
        self.queryset = GroupMessage.objects.filter(group = kwargs.get('pk'))
        return super().get(request, *args, **kwargs)


def notify_group_settings_updated(group_id, settings_data):
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f'group_chat_{group_id}',
        {
            'type': 'group_settings_updated_handler',
            'settings': settings_data
        }
    )


class GroupSettingsRetrieveUpdate(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated & IsGroupChatAdmin | IsSafeMethodsRequest & IsGroupChatMember]
    queryset = GroupSettings.objects.all()
    serializer_class = GroupSettingsSerializer

    def perform_update(self, serializer):
        settings = serializer.save()
        notify_group_settings_updated(settings.group_id, serializer.data)


class GroupChatJoin(generics.CreateAPIView):
    permission_classes = [IsAuthenticated & IsNotClosedEnrollGroup]
    queryset = GroupMember.objects.all()
    serializer_class = GroupMemberSerializer

    def post(self, request, *args, **kwargs):
        group_id = kwargs.get('pk')
        if GroupBlockedMember.objects.filter(group_id=group_id, user=request.user).exists():
            return Response(
                {"error": "You are blocked from joining this group."},
                status=status.HTTP_403_FORBIDDEN
            )

        data = {x: y for x, y in request.data.items()}
        data['user'] = request.user.id
        data['chat'] = group_id
        serializer = self.serializer_class(data=data)
        serializer.is_valid(raise_exception=True)
        member = serializer.save()
        notify_chat_user_new_room(request.user.id, 'group', group_id)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)


class GroupChatMembersList(generics.ListAPIView):
    permission_classes = [IsAuthenticated & IsGroupChatMember]
    serializer_class = GroupMemberSerializer

    def get_queryset(self):
        return GroupMember.objects.filter(chat=self.kwargs.get('pk'))


class GroupChatBlockedMembersList(generics.ListAPIView):
    permission_classes = [IsAuthenticated & IsGroupChatAdmin]
    serializer_class = GroupBlockedMemberSerializer

    def get_queryset(self):
        return GroupBlockedMember.objects.filter(group=self.kwargs.get('pk'))


class GroupChatBlockMember(APIView):
    permission_classes = [IsAuthenticated & IsGroupChatAdmin]

    def post(self, request, pk, member_pk, *args, **kwargs):
        group = get_object_or_404(GroupChat, pk=pk)
        if member_pk == request.user.id:
            return Response(
                {"error": "Admins cannot block themselves."},
                status=status.HTTP_400_BAD_REQUEST
            )

        member = GroupMember.objects.filter(chat=group, user_id=member_pk).first()
        if member and member.role == 'group admin':
            return Response(
                {"error": "Cannot block another group admin."},
                status=status.HTTP_403_FORBIDDEN
            )

        if member:
            member.delete()

        blocked_member, created = GroupBlockedMember.objects.get_or_create(group=group, user_id=member_pk)
        status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        serializer = GroupBlockedMemberSerializer(blocked_member)
        return Response(serializer.data, status=status_code)


class GroupChatUnblockMember(APIView):
    permission_classes = [IsAuthenticated & IsGroupChatAdmin]

    def delete(self, request, pk, member_pk, *args, **kwargs):
        blocked_member = GroupBlockedMember.objects.filter(group_id=pk, user_id=member_pk).first()
        if not blocked_member:
            return Response(
                {"detail": "Blocked member not found."},
                status=status.HTTP_404_NOT_FOUND
            )
        blocked_member.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class GroupAdminsList(generics.ListAPIView):
    permission_classes = [IsAuthenticated & IsGroupChatMember]
    serializer_class = GroupMemberSerializer

    def get_queryset(self):
        return GroupMember.objects.filter(
            chat=self.kwargs.get('pk'),
            role='group admin'
        )


class PromoteMemberToAdmin(generics.UpdateAPIView):
    # What if the owner is null
    permission_classes = [IsAuthenticated & IsGroupChatOwner]
    queryset = GroupMember.objects.all()
    serializer_class = GroupMemberSerializer

    def get_object(self):
        return GroupMember.objects.get(
            chat=self.kwargs.get('pk'),
            user=self.kwargs.get('member_pk')
        )

    def update(self, request, *args, **kwargs):
        member = self.get_object()
        member.role = 'group admin'
        member.save()
        return Response(GroupMemberSerializer(member).data, status=status.HTTP_200_OK)


class DemoteAdminToMember(generics.UpdateAPIView):
    permission_classes = [IsAuthenticated & IsGroupChatOwner]
    queryset = GroupMember.objects.all()
    serializer_class = GroupMemberSerializer

    def get_object(self):
        return GroupMember.objects.get(
            chat=self.kwargs.get('pk'),
            user=self.kwargs.get('member_pk')
        )

    def update(self, request, *args, **kwargs):
        member = self.get_object()

        if member.user_id == request.user.id:
            return Response(
                {"error": "Group owner cannot downgrade themselves."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if member.role != 'group admin':
            return Response(
                {"error": "User is not a group admin."},
                status=status.HTTP_400_BAD_REQUEST
            )

        member.role = 'group member'
        member.save()
        return Response(GroupMemberSerializer(member).data, status=status.HTTP_200_OK)


# Created while creating the contact list
class PrivateChatList(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PrivateChatSerializer
    
    def get(self, request, *args, **kwargs):
        self.queryset = PrivateChat.objects.filter(
                        Q(first_side=request.user) | Q(second_side=request.user)
                    )
        return super().get(request, *args, **kwargs)


# deleted while added to the block list
class PrivateChatRetrieve(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PrivateChatSerializer

    def get(self, request, *args, **kwargs):
        self.queryset = PrivateChat.objects.filter(
                        Q(first_side=request.user) | Q(second_side=request.user)
                    ).distinct()
        return super().get(request, *args, **kwargs)



class PrivateMessageList(generics.ListAPIView):
    permission_classes = [IsAuthenticated & IsPrivateChatMember]
    serializer_class = PrivateMessageSerializer

    def get(self, request: Request, *args, **kwargs):
        self.queryset = PrivateMessage.objects.filter(chat = kwargs.get('pk'))
        return super().get(request, *args, **kwargs)

