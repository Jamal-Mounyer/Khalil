from django.db import models
from django.contrib.auth.models import AbstractUser
# Create your models here.

class User(AbstractUser):
    ROLE_CHOICES = (
        ('user', 'User'),
        ('admin', 'Admin'),
        ('certified user', 'Certified User'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='user')

    def __str__(self):
        return self.username
    

class PersonalSettings(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    theme = models.CharField(max_length=20, default='light')
    language = models.CharField(max_length=20, default='en')


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    mid_name = models.CharField(max_length=100, blank=True)
    GENDER_CHOICES = (
        ('male', 'Male'),
        ('female', 'Female'),
    )
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)
    date_of_birth = models.DateField(null=True, blank=True)
    phone_number = models.CharField(max_length=20, blank=True)
    # add regions region = models.CharField(max_length=100, blank=True)
    # add profile image url profile_image_url = models.CharField(blank=True)


class UserStatus(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    status_message = models.CharField(max_length=255, blank=True)
    is_online = models.BooleanField(default=False)


class UserContact(models.Model):
    owner_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='contacts')
    contacted_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='contact_of')
    created_at = models.DateTimeField(auto_now_add=True)
    contact_nickname = models.CharField(max_length=100, blank=True)

    class Meta:
        unique_together = ('owner_user', 'contacted_user') # Ensure a user cannot have the same contact multiple times


class BlockedUser(models.Model):
    blocker = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocked_users')
    blocked_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocked_by')
    blocked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('blocker', 'blocked_user') # Ensure a user cannot block the same user multiple times


