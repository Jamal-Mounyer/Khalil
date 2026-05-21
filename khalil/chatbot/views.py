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
    permission_classes = [IsAuthenticated]
    serializer_class = AIPromptSerializer

    def get_queryset(self):
        return Prompt.objects.filter(chat = self.kwargs.get('pk'))

    def post(self, request, *args, **kwargs):
        prompt = request.data.get('prompt')

        api_response = requests.post(
            'http://127.0.0.1:5000/query/',
            json={'query': prompt,
                  'session_id': 'string',
                  'verbose': False
                  },
            timeout=60
        )
        serializer = self.serializer_class(data={
            'chat': kwargs.get('pk'), 
            'content': prompt, 
# The next line maybe wrong depending on the returned json, or need to be decodded
            'response_message': api_response.json()['answer'],
            'rating': 5
        })

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(api_response.json(), status=api_response.status_code)
    

class AIChatListCreate(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = AIChatSerializer

    def get_queryset(self):
        return AIChat.objects.filter(created_by = self.request.user)
        
    def post(self, request, *args, **kwargs):
        data = {x:y for x, y in request.data.items()}
        data['created_by'] = request.user.id
        serializer = self.serializer_class(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        headers = self.get_success_headers(serializer.data)

        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
