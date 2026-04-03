from django.urls import path
from .views import *

# Do not depend on them for creation they are not complete (Just for testing)
urlpatterns = [
    path('', Group.as_view(), name='list_create_groups'),
    path('private-chat/', PrivateChatListCreate.as_view()),
]

