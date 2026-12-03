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


class GroupSettingsSerializer(serializers.ModelSerializer):
    group_icon_url = serializers.SerializerMethodField()

    class Meta:
        model = GroupSettings
        fields = ('id', 'group', 'is_only_admins_chat', 
                  'group_icon', 'is_closed_enroll', 'group_icon_url')
        read_only_fields = ('group', 'id')

    def get_group_icon_url(self, obj):
        request = self.context.get('request')
        if obj.group_icon:
            return request.build_absolute_uri(obj.group_icon.url)
        return None


class GroupMemberSerializer(serializers.ModelSerializer):

    class Meta:
        model = GroupMember
        fields = ('user', 'chat', 'role', 'last_read_message')
    

class GroupBlockedMemberSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = GroupBlockedMember
        fields = ('id', 'group', 'user', 'user_username', 'blocked_at')
        read_only_fields = ('id', 'group', 'user_username', 'blocked_at')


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