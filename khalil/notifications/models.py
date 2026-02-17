from django.db import models
from django.conf import settings

# Create your models here.
class Notification(models.Model):
    type = models.CharField(max_length=50)
    content = models.TextField()
    action_link = models.URLField(blank=True)


class NotifiedUser(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    notification = models.ForeignKey(Notification, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        unique_together = ('user', 'notification') # Ensure a user cannot receive the same notification multiple times
