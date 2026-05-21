from django.urls import path
from .views import *

urlpatterns = [
    path('group-chat/', GroupChatListCreate.as_view()),
    path('group-chat/search/', GroupChatSearch.as_view()),
    path('group-chat/<int:pk>/', GroupChatRetrieveDelete.as_view()),
    path('group-chat/<int:pk>/change-name/', GroupChatUpdate.as_view()),
    path('group-chat/<int:pk>/messages/', GroupMessageList.as_view()),
    path('group-chat/<int:pk>/settings/', GroupSettingsRetrieveUpdate.as_view()),
    path('group-chat/<int:pk>/join/', GroupChatJoin.as_view()),
    path('group-chat/<int:pk>/quit/', GroupChatQuit.as_view()),
    path('group-chat/<int:pk>/mark-read/', GroupChatMarkRead.as_view()),
    path('group-chat/unread-messages/', GroupChatUnreadMessages.as_view()),
    path('group-chat/<int:pk>/members/', GroupChatMembersList.as_view()),
    path('group-chat/<int:pk>/admins/', GroupAdminsList.as_view()),
    path('group-chat/<int:pk>/admins/<int:member_pk>/', PromoteMemberToAdmin.as_view()),
    path('group-chat/<int:pk>/admins/<int:member_pk>/demote/', DemoteAdminToMember.as_view()),
    path('group-chat/<int:pk>/members/<int:member_pk>/block/', GroupChatBlockMember.as_view()),
    path('group-chat/<int:pk>/blocked-members/', GroupChatBlockedMembersList.as_view()),
    path('group-chat/<int:pk>/blocked-members/<int:member_pk>/', GroupChatUnblockMember.as_view()),
    path('private-chat/', PrivateChatList.as_view()),
    path('private-chat/<int:pk>/', PrivateChatRetrieve.as_view()),
    path('private-chat/<int:pk>/messages/', PrivateMessageList.as_view()),
    path('private-chat/<int:pk>/mark-read/', PrivateChatMarkRead.as_view()),
    path('private-chat/unread-messages/', PrivateChatUnreadMessages.as_view()),
]

