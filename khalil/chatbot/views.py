from .models import *
from .serializers import *
import requests
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated, BasePermission
from rest_framework import status

class OwnChat(BasePermission):
    def has_permission(self, request, view):
        chat = AIChat.objects.get(pk = view.kwargs.get('pk'))
        return chat.created_by == request.user

class AIChatPromptsListCreate(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated ]

    def get(self, request, *args, **kwargs):
        self.queryset = Prompt.objects.filter(chat = kwargs.get('pk'))
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        prompt = request.data.get('prompt')

        api_response = requests.post(
            'https://httpbin.org/post',
            json={'query': prompt,
                  'session_id': 'string',
                  'verbose': False
                  },
            timeout=30
        )
# After connecting to the real server
# Prompt.objects.create()
        return Response(api_response.json(), status=api_response.status_code)
    

class AIChatListCreate(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = AIChatSerializer

    def get(self, request, *args, **kwargs):
        self.queryset = AIChat.objects.filter(created_by = request.user)
        return super().get(request, *args, **kwargs)
    
    def post(self, request, *args, **kwargs):
        data = {x:y for x, y in request.data.items()}
        data['created_by'] = request.user.id
        serializer = self.serializer_class(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
