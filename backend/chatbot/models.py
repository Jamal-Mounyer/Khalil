from django.db import models
from django.conf import settings

UserModel = settings.AUTH_USER_MODEL

class AIChat(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(UserModel, on_delete=models.CASCADE, null=False)

    class Meta:
        ordering = ('-created_at',)


class Prompt(models.Model):
    chat = models.ForeignKey(AIChat, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    content = models.TextField()
    response_message = models.TextField()
    rating = models.IntegerField(null=True, blank=True)

    class Meta:
        ordering = ('-created_at',)
