from django.db import models
from django.conf import settings


# Create your models here.
class Chat(models.Model):
    CHAT_TYPE = (
        ('private', 'Private'),
        ('group', 'Group'),
        ('course group', 'Course Group'),
    )
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    type = models.CharField(max_length=15, choices=CHAT_TYPE)
    chat_name = models.CharField(max_length=255, blank=True)


class ChatSettings(models.Model):
    chat = models.OneToOneField(Chat, on_delete=models.CASCADE)
    is_only_admins_chat = models.BooleanField(default=False)
    chat_icon_url = models.URLField(blank=True)


class ChatMember(models.Model):
    RoleChoices = (
        ('admin', 'Admin'),
        ('member', 'Member'),
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    chat = models.ForeignKey(Chat, on_delete=models.CASCADE)
    join_date = models.DateTimeField(auto_now_add=True)
    role = models.CharField(max_length=10, choices=RoleChoices, default='member')

    class Meta:
        unique_together = ('user', 'chat') # Ensure a user cannot join the same chat multiple times


class Message(models.Model):
    chat = models.ForeignKey(Chat, on_delete=models.CASCADE)
    reply_to_message = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL)

    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    content = models.TextField()
    created_at  = models.DateTimeField(auto_now_add=True)


class Prompt(models.Model):
    chat = models.ForeignKey(Chat, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    content = models.TextField()
    response_message = models.TextField()
    rating = models.IntegerField(null=True, blank=True)