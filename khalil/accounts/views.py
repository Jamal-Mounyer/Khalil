from .models import CustomUser
# from django.contrib.auth import login, authenticate, logout
# from .forms import RegisterForm
from .serializers import RegisterNormalUserSerializer
from rest_framework.response import Response
from rest_framework.request import Request
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny

# Create your views here.
class NormalCustomUserCreate(APIView):
    permission_classes = [AllowAny]

    def post(self, request:Request):
        reg_serializer = RegisterNormalUserSerializer(data = request.data)

        if reg_serializer.is_valid():
            new_user = reg_serializer.save()

            if new_user:
                return Response(status=status.HTTP_201_CREATED)
        
        return Response(reg_serializer.errors, status=status.HTTP_400_BAD_REQUEST)