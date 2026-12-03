from django.db import models
from django.conf import settings

# Create your models here.
class Report(models.Model):
    REPORT_TYPES = (
        ('spam', 'Spam'),
        ('inappropriate content', 'Inappropriate Content'),
        ('Hate speech / discrimination', 'Hate speech / discrimination'),
        ('Impersonation', 'Impersonation'),
        ('Account hacking', 'Account hacking'),
        ('Inappropriate profile information','Inappropriate profile information'),
        
        ('bug', 'Report a bug'),
        ('Performance issues', 'Performance issues'),
        ('Feature request','Feature request'),
        ('other', 'Other'),
    )

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    type = models.CharField(max_length=100, choices=REPORT_TYPES)
    title = models.CharField(max_length=255)
    content = models.TextField()

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return self.title