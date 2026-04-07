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
    
    def post(self, request, *args, **kwargs):
        request.data['created_by'] = request.user.id
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        group = serializer.save()
        headers = self.get_success_headers(serializer.data)
        GroupSettings.objects.create(group = group)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)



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
        self.queryset = GroupMessage.objects.filter(group = request.data['pk'])
        return super().get(request, *args, **kwargs)


class GroupSettingsRetrieveUpdate:
    pass


# Created while creating the contact list
class PrivateChatList(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PrivateChatSerializer
    
    def get(self, request, *args, **kwargs):
        self.queryset = PrivateChat.objects.filter(
                        Q(first_side=request.user) | Q(second_side=request.user)
                    ).distinct()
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
        self.queryset = PrivateMessage.objects.filter(chat = request.data['pk'])
        return super().get(request, *args, **kwargs)



