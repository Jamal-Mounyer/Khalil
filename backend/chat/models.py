from django.db import models
from django.conf import settings
from django.db.models import Q, F
from django.core.exceptions import ValidationError

# Create your models here.
class PrivateChat(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    first_side = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='first_side')
    second_side = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='second_side')

    def clean(self):
        if self.first_side == self.second_side:
            raise ValidationError("A user cannot be related to themselves.")

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=~Q(first_side=F("second_side")),
                name="first_side_not_equal_second_side"
            )
        ]
        unique_together = ('first_side', 'second_side') 



class PrivateMessage(models.Model):
    chat = models.ForeignKey(PrivateChat, on_delete=models.CASCADE, null=False, blank=False)
    reply_to_message = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL)

    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return self.content


class GroupChat(models.Model):
    Group_TYPE = (
        ('group', 'Group'),
        ('course group', 'Course Group'),
    )
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    type = models.CharField(max_length=15, choices=Group_TYPE)
    group_name = models.CharField(max_length=255, unique=True, null=False)    

    class Meta:
        ordering = ('group_name', '-created_at',)

    def __str__(self):
        return self.group_name    


def group_image_path(instance, filename):
    return f'group_icons/group_{instance.id}/{filename}'

class GroupSettings(models.Model):
    group = models.OneToOneField(GroupChat, on_delete=models.CASCADE, related_name='settings')
    is_only_admins_chat = models.BooleanField(default=False)
    group_icon = models.ImageField(upload_to=group_image_path,
        null=True,
        blank=True
    )
    is_closed_enroll = models.BooleanField(default=False)
    # is_request_needed = models.BooleanField(default=False)
    

class PrivateChatReadStatus(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    chat = models.ForeignKey(PrivateChat, on_delete=models.CASCADE)
    last_read_message = models.ForeignKey(PrivateMessage, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        unique_together = ('user', 'chat')


class GroupBlockedMember(models.Model):
    group = models.ForeignKey(GroupChat, on_delete=models.CASCADE, related_name='blocked_members')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='blocked_group_memberships')
    blocked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-blocked_at',)
        unique_together = ('group', 'user')


class GroupMessage(models.Model):
    group = models.ForeignKey(GroupChat, on_delete=models.CASCADE, null=False, blank=False)
    reply_to_message = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL)

    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta: 
        ordering = ('-created_at',)

    def __str__(self):
        return self.content


class GroupMember(models.Model):
    RoleChoices = (
        ('group admin', 'Admin'),
        ('group member', 'Member'),
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=False, blank=False)
    chat = models.ForeignKey(GroupChat, on_delete=models.CASCADE, null=False, blank=False)
    join_date = models.DateTimeField(auto_now_add=True)
    role = models.CharField(max_length=15, choices=RoleChoices, default='group member')
    last_read_message = models.ForeignKey(GroupMessage , on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ('join_date',)
        unique_together = ('user', 'chat') # Ensure a user cannot join the same chat multiple times
