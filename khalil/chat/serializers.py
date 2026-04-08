from rest_framework import serializers
from .models import *

class GroupChatSerializer(serializers.ModelSerializer):

    class Meta:
        model = GroupChat
        fields = ('__all__')  
        read_only_fields = ('id', 'created_at',)


class GroupChatUpdateSerializer(serializers.ModelSerializer):

    class Meta:
        model = GroupChat
        fields = ('group_name',)  


class GroupMessageSerializer(serializers.ModelSerializer):

    class Meta:
        model = GroupMessage
        fields = ('__all__')


class PrivateChatSerializer(serializers.ModelSerializer):

    class Meta:
        model = PrivateChat
        fields = ('__all__')
        read_only_fields = ('created_at',)


class PrivateMessageSerializer(serializers.ModelSerializer):

    class Meta:
        model = PrivateMessage
        fields = ('__all__')
        read_only_fields = ('__all__',)