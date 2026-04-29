from .models import *
from chat.models import PrivateChat
from .serializers import *
from .utils import create_reset_token
from chat.serializers import PrivateChatSerializer
from django.core.mail import send_mail
from django.contrib.auth.hashers import make_password
from rest_framework.response import Response
from rest_framework.request import Request
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser, BasePermission, SAFE_METHODS
from rest_framework import generics
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import AccessToken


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


class UserSearch(generics.ListAPIView):
    serializer_class = AccountsSearchSerializer

    def get_queryset(self):
        query = self.request.query_params.get('username', '')
        if query:
            return CustomUser.objects.filter(username__icontains=query).exclude(id=self.request.user.id)
        return CustomUser.objects.none()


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

        chat = PrivateChat.objects.filter(second_side = request.data['owner_id']
                                          , first_side = request.data['contact_user_id'])
        if(not chat.exists()):
            serializer2 = PrivateChatSerializer(data = {'first_side': request.data['owner_id'],
                                                        'second_side': request.data['contact_user_id']})
            
            serializer2.is_valid(raise_exception=True)
            serializer2.save()

        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

# For it to work, you need to connect to mobile hotpost because the wifi blocks smtp
class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)

        if serializer.is_valid():
            email = serializer.validated_data['email']

            # Always respond same message (security)
            try:
                user = CustomUser.objects.get(email=email)

                token = create_reset_token(user)

                reset_link = f"http://your-frontend.com/reset-password?token={token}"
                send_mail(
                    subject="Reset Password",
                    message=f"Reset your password using this link: {reset_link}",
                    from_email="jamal.aldeen.almoner1@gmail.com",
                    recipient_list=[email],
                )

            except CustomUser.DoesNotExist:
                pass

            return Response({"message": "If email exists, reset link was sent"})

        return Response(serializer.errors, status=400)
    

class ResetPasswordView(APIView):
    def post(self, request):
        token_str = request.data.get("token")
        new_password = request.data.get("new_password")

        if not token_str or not new_password:
            return Response({"error": "Missing fields"}, status=400)

        try:
            token = AccessToken(token_str)

            # Validate purpose
            if token.get("type") != "password_reset":
                return Response({"error": "Invalid token type"}, status=400)

            user_id = token.get("user_id")
            user = CustomUser.objects.get(id=user_id)

            user.password = make_password(new_password)
            user.save()

            return Response({"message": "Password reset successful"})

        except Exception:
            return Response({"error": "Invalid or expired token"}, status=400)
        

class AccountSettingsRetrieveUpdate(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated]
    queryset = UserSettings.objects.all()
    serializer_class = UserSettingsSerializer

    def get_object(self):
        obj = UserSettings.objects.get(user_id = self.request.user.id)
        return obj if(obj.DoesNotExist()) else Response(status=status.HTTP_404_NOT_FOUND)

