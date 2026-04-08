from .models import *
from .serializers import *
from chat.serializers import PrivateChatSerializer
from rest_framework.response import Response
from rest_framework.request import Request
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser, BasePermission, SAFE_METHODS
from rest_framework import generics
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.views import TokenObtainPairView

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
    

class AccountList(generics.ListAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = AccountsSerializer
    queryset = CustomUser.objects.all()


class IsMyOwnAccount(BasePermission):
    def has_object_permission(self, request: Request, view, obj):
        return obj.id == request.user.id


class AccountDetailUpdateDestroy(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated & IsMyOwnAccount]
    queryset = CustomUser.objects.all()
    serializer_class = AccountsSerializer

    def get_object(self):
        obj = CustomUser.objects.get(id = self.request.user.id)
        return obj if(obj.DoesNotExist()) else Response(status=status.HTTP_404_NOT_FOUND)
    

class AccountDetail(generics.RetrieveAPIView):
    permission_classes = [IsAdminUser | IsMyOwnAccount]
    queryset = CustomUser.objects.all()
    serializer_class = AccountsSerializer


class NormalUserLogin(TokenObtainPairView):
    def post(self, request: Request, *args, **kwargs) -> Response:
        serializer = self.get_serializer(data=request.data)

        try:
            serializer.is_valid(raise_exception=True)
        except TokenError as e:
            raise InvalidToken(e.args[0]) from e

        data = request.data
        try:
            logged_in_user = CustomUser.objects.get(username = data['username'])
        
        except:
            logged_in_user = CustomUser.objects.get(email = data['username'])

        returned_data = {x: y for x,y in serializer.validated_data.items()}
        returned_data['role'] = logged_in_user.role

        return Response(returned_data, status=status.HTTP_200_OK)


class ContactListListCreate(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ContactListSerializer

    def get(self, request, *args, **kwargs):
        self.queryset = UserContactList.objects.filter(owner_id = request.user)
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        request.data['owner_id'] = request.user.id
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)

        serializer2 = PrivateChatSerializer(data = {'first_side': request.data['owner_id'],
                                                    'second_side': request.data['contact_user_id']})
        
        serializer2.is_valid(raise_exception=True)
        serializer2.save()

        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
