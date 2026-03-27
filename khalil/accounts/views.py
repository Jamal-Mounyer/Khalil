from .models import CustomUser
from .serializers import RegisterNormalUserSerializer, AccountsSerializer
from rest_framework.response import Response
from rest_framework.request import Request
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser, BasePermission, SAFE_METHODS
from rest_framework.generics import ListAPIView, RetrieveUpdateDestroyAPIView, RetrieveAPIView
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.settings import api_settings


# Create your views here.
class NormalCustomUserCreate(APIView):
    permission_classes = [AllowAny]

    def post(self, request:Request):
        reg_serializer = RegisterNormalUserSerializer(data = request.data)

        if reg_serializer.is_valid():
            new_user: CustomUser = reg_serializer.save()

            if new_user:
                # new_user.user_permissions.set()
                return Response(status=status.HTTP_201_CREATED)
        
        return Response(reg_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    

class AccountList(ListAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = AccountsSerializer
    queryset = CustomUser.objects.all()


class IsMyOwnAccount(BasePermission):
    def has_object_permission(self, request: Request, view, obj):
        return obj.id == request.user.id


class AccountDetailUpdateDestroy(RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated & IsMyOwnAccount]
    queryset = CustomUser.objects.all()
    serializer_class = AccountsSerializer

    def get_object(self):
        obj = CustomUser.objects.get(id = self.request.user.id)
        return obj if(obj.DoesNotExist()) else Response(status=status.HTTP_404_NOT_FOUND)
    

class AccountDetail(RetrieveAPIView):
    permission_classes = [IsAdminUser | IsMyOwnAccount]
    queryset = CustomUser.objects.all()
    serializer_class = AccountsSerializer


