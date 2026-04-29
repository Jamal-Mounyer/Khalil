from .models import *
from .permissions import *
from .serializers import *
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status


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


class GroupSettingsRetrieveUpdate(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated & IsGroupChatAdmin | IsSafeMethodsRequest & IsGroupChatMember]
    queryset = GroupSettings.objects.all()
    serializer_class = GroupSettingsSerializer


class GroupChatJoin(generics.CreateAPIView):
    permission_classes = [IsAuthenticated & IsNotClosedEnrollGroup]
    queryset = GroupMember.objects.all()
    serializer_class = GroupMemberSerializer

    def post(self, request, *args, **kwargs):
        data = {x: y for x, y in request.data.items()}
        data['user'] = request.user.id
        data['chat'] = kwargs.get('pk')
        serializer = self.serializer_class(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)


class GroupChatMembersList(generics.ListAPIView):
    permission_classes = [IsAuthenticated & IsGroupChatMember]
    queryset = GroupMember.objects.all()
    serializer_class = GroupMemberSerializer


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

