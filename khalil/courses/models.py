from django.db import models
from django.conf import settings

# Create your models here.

class Course(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    last_updated_at = models.DateTimeField(auto_now=True)
    thumbnail_url = models.URLField(blank=True)

    def __str__(self):
        return self.title
    

class CourseElement(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    title = models.CharField(max_length=255)
    ELEMENT_TYPE = (
        ('audio', 'Audio'),
        ('video', 'Video'),
        ('document', 'Document'),
    )
    type = models.CharField(max_length=20, choices=ELEMENT_TYPE)
    url = models.URLField(blank=True)
    duration = models.IntegerField(null=True, blank=True)
    position_index = models.IntegerField()
    brief_description = models.TextField(blank=True)


class CourseEnrollment(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    last_accessed_at = models.DateTimeField(null=True, blank=True)
    progress_percentage = models.FloatField(default=0.0)
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'course') # Ensure a user cannot enroll in the same course multiple times


class CourseElementProgress(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    course_element = models.ForeignKey(CourseElement, on_delete=models.CASCADE)
    status = models.CharField(max_length=50, default='not_started')
    last_accessed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('user', 'course_element') # Ensure a user cannot have multiple progress records for the same course element


class CourseChatGroup(models.Model):
    course = models.OneToOneField(Course, on_delete=models.CASCADE)
    chat = models.ForeignKey('chat.Chat', on_delete=models.CASCADE)

