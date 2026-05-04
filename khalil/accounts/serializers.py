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
    profile_image_url = serializers.SerializerMethodField()

    class Meta:
        model = CustomUser
        fields = ('id', 'email', 'username', 'gender', 'dob', 'status_message', 'created_at', 'profile_image_url')
        read_only_fields = ['id', 'email', 'username', 'gender', 'dob', 'status_message', 'created_at', 'profile_image_url']

    def get_profile_image_url(self, obj):
        request = self.context.get('request')
        try:
            settings = UserSettings.objects.get(user_id=obj)
            if settings.profile_image:
                return request.build_absolute_uri(settings.profile_image.url) if request else settings.profile_image.url
        except UserSettings.DoesNotExist:
            pass
        return None


class PublicUserSerializer(serializers.ModelSerializer):
    profile_image_url = serializers.SerializerMethodField()

    class Meta:
        model = CustomUser
        fields = (
            'id', 'email', 'username', 'gender', 
            'dob', 'status_message', 'created_at', 'profile_image_url'
        )
        read_only_fields = fields

    def get_profile_image_url(self, obj):
        request = self.context.get('request')
        try:
            settings = UserSettings.objects.get(user_id=obj)
            if settings.profile_image:
                return request.build_absolute_uri(settings.profile_image.url) if request else settings.profile_image.url
        except UserSettings.DoesNotExist:
            pass
        return None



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


class UserBlockListSerializer(serializers.ModelSerializer):
    owner_username = serializers.CharField(source='owner_id.username', read_only=True)
    blocked_username = serializers.CharField(source='blocked_user_id.username', read_only=True)

    class Meta:
        model = UserBlockList
        fields = ('id', 'owner_id', 'owner_username', 'blocked_user_id', 'blocked_username', 'blocked_at')
        read_only_fields = ('id', 'owner_id', 'owner_username', 'blocked_username', 'blocked_at')

    def validate_blocked_user_id(self, value):
        request = self.context.get('request')
        if request and request.user == value:
            raise serializers.ValidationError('Cannot block yourself.')
        if request and UserBlockList.objects.filter(owner_id=request.user, blocked_user_id=value).exists():
            raise serializers.ValidationError('User is already blocked.')
        return value

    def create(self, validated_data):
        return UserBlockList.objects.create(owner_id=self.context['request'].user, **validated_data)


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


class CertificationRequestSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source='user_id.username', read_only=True)
    user_email = serializers.CharField(source='user_id.email', read_only=True)
    cv_url = serializers.SerializerMethodField()

    class Meta:
        model = CertificationRequest
        fields = ('id', 'user_id', 'user_username', 'user_email', 'cv', 'cv_url', 'status', 
                  'created_at', 'reviewed_at', 'reviewed_by', 'rejection_reason')
        read_only_fields = ('id', 'user_id', 'user_username', 'user_email', 'cv_url', 
                           'status', 'created_at', 'reviewed_at', 'reviewed_by', 'rejection_reason')

    def get_cv_url(self, obj):
        request = self.context.get('request')
        if obj.cv:
            return request.build_absolute_uri(obj.cv.url)
        return None


class CertificationRequestCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CertificationRequest
        fields = ('cv',)

    def create(self, validated_data):
        existing = CertificationRequest.objects.filter(
            user_id=self.context['request'].user,
            status='pending'
        ).exists()
        
        if existing:
            raise serializers.ValidationError('You already have a pending certification request.')
        
        if self.context['request'].user.role in ('cu', 'au'):
            raise serializers.ValidationError('Only normal users may submit a certification request.')
        
        return CertificationRequest.objects.create(
            user_id=self.context['request'].user,
            **validated_data
        )


class CertificationRequestReviewSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=['approved', 'rejected'])
    rejection_reason = serializers.CharField(required=False, allow_blank=True)

    def validate(self, data):
        if data['status'] == 'rejected' and not data.get('rejection_reason'):
            raise serializers.ValidationError('Rejection reason is required when rejecting a request.')
        return data
