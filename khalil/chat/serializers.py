from rest_framework import serializers
from .models import *

# Serializers need rework on
class GroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = GroupChat
        fields = ('__all__')


class PrivateChatSerializer(serializers.ModelSerializer):

    class Meta:
        model = PrivateChat
        fields = ('__all__')


class PrivateMessageSerializer(serializers.ModelSerializer):

    class Meta:
        model = PrivateMessage
        fields = ('id', 'chat', 'reply_to_message', 'sender', 'content', 'created_at')
        read_only_fields = ('id',)