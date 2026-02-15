from django.db import models
from django.conf import settings

# Create your models here.
class Report(models.Model):
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    REPORT_TYPES = (
    ('spam', 'Spam'),
    ('abuse', 'Abuse'),
    ('inappropriate content', 'Inappropriate Content'),
    ('other', 'Other'),
    )
    type = models.CharField(max_length=100, choices=REPORT_TYPES)
    title = models.CharField(max_length=255)
    content = models.TextField()