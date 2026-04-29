from rest_framework import serializers
from .models import *
from rest_framework_simplejwt.serializers import TokenObtainSerializer
from rest_framework_simplejwt.settings import api_settings
from django.contrib.auth.models import update_last_login
from django.contrib.auth import get_user_model, authenticate
from rest_framework_simplejwt.tokens import RefreshToken
from typing import Any

class AccountsSerializer(serializers.ModelSerializer):

    class Meta:
        model = CustomUser
        fields = ('id', 'email', 'username', 'role', 'first_name', 
                  'mid_name', 'last_name', 'gender', 'dob', 'phone_number', 'status_message', 'created_at')
        read_only_fields = ['created_at', 'role', 'id']


class AccountsSearchSerializer(serializers.ModelSerializer):

    class Meta:
        model = CustomUser
        fields = ('id', 'email', 'username', 'gender', 'dob', 'status_message', 'created_at')
        read_only_fields = ['id', 'email', 'username', 'gender', 'dob', 'status_message', 'created_at']



class RegisterNormalUserSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = CustomUser
        fields = ('email', 'username', 'password', 'first_name', 
                  'mid_name', 'last_name', 'gender', 'dob', 'phone_number')
        extra_kwargs = {'password': {'write_only': True}}

    def create(self, validated_data):
        return self.Meta.model.objects.create_user(**validated_data)
    

class CustomTokenObtainPairSerializer(TokenObtainSerializer):
    token_class = RefreshToken
    username_field = get_user_model().USERNAME_FIELD


    def validate(self, attrs: dict[str, Any]) -> dict[str, str]:
        authenticate_kwargs = {
            self.username_field: attrs[self.username_field],
            "password": attrs["password"],
        }
        try:
            authenticate_kwargs["request"] = super().context["request"]
        except KeyError:
            pass

        user = authenticate(**authenticate_kwargs)
        
        
        if user is None:        
            UserModel = get_user_model()
            user_name = UserModel.objects.get(email = attrs[self.username_field]).username
            attrs[self.username_field] = user_name

        data = super().validate(attrs)

        refresh = self.get_token(self.user)

        data["refresh"] = str(refresh)
        data["access"] = str(refresh.access_token)

        if api_settings.UPDATE_LAST_LOGIN:
            update_last_login(None, self.user)

        return data
    


class ContactListSerializer(serializers.ModelSerializer):
    owner_username = serializers.CharField(source='owner_id.username', read_only=True)
    contact_user_username = serializers.CharField(source='contact_user_id.username', read_only=True)

    class Meta:
        model = UserContactList
        fields = ('owner_id', 'owner_username', 'contact_user_id', 'contact_user_username', 'created_at')
        read_only_fields = ('owner_username', 'contact_user_username')


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        return value.lower().strip()
    

class UserSettingsSerializer(serializers.ModelSerializer):
    profile_image_url = serializers.SerializerMethodField()

    class Meta:
        model = UserSettings
        fields = ('id', 'theme', 'language',
                  'profile_image', 'is_only_contact_chat', 'profile_image_url')
        read_only_fields = ('id', )

    def get_profile_image_url(self, obj):
        request = self.context.get('request')
        if obj.profile_image:
            return request.build_absolute_uri(obj.profile_image.url)
        return None
