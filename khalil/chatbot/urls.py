from django.urls import path
from .views import *

urlpatterns = [
    path('chat/', AIChatListCreate.as_view()),
    path('chat/<int:pk>/prompts/', AIChatPromptsListCreate.as_view())
]
