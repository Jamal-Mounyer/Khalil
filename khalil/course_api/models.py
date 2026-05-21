from django.db import models
from django.utils.text import slugify
from django.conf import settings

# Create your models here.

def course_thumbnail_path(instance, filename):
    return f'course_thumbnails/course_{instance.id}/{filename}'


class Course(models.Model):
    title = models.CharField(max_length=255, unique=True)
    description = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_updated_at = models.DateTimeField(auto_now=True)
    slug = models.SlugField(max_length=250, unique=True, default='')
    thumbnail = models.ImageField(upload_to=course_thumbnail_path, 
                                  blank=True, null=True)

    class Meta:
        ordering = ('-created_at',)
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title
    

class CourseElement(models.Model):
    ELEMENT_TYPE = (
        ('audio', 'Audio'),
        ('video', 'Video'),
        ('quiz', 'quiz'),
        ('document', 'Document'),
    )

    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    title = models.CharField(max_length=255)
    type = models.CharField(max_length=20, choices=ELEMENT_TYPE)
    url = models.URLField(null=False, blank=False)
    duration = models.DurationField(null=True, blank=True)
    position_index = models.IntegerField(null=False, blank=False)
    brief_description = models.TextField(blank=True)

    class Meta:
        # to ensure a user course can't have the same element multiple times
        constraints = [
            models.UniqueConstraint(
                fields=['course', 'title'],
                name='unique_course_title'
            ),
            models.UniqueConstraint(
                fields=['course', 'position_index'],
                name='unique_course_position-index'
            ),
        ]

        ordering = ('position_index',)



    def __str__(self):
        return self.title


class CourseEnrollment(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    last_accessed_at = models.DateTimeField(auto_now_add=True)
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # to ensure a user cannot enroll in the same course multiple times
        unique_together = ('user', 'course') 


class CourseElementProgress(models.Model):
    status = (
        ('not_started','not started'),
        ('skipped', 'skipped'),
        ('in_progress', 'in progress'),
        ('finished', 'finished'),
    )

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    course_element = models.ForeignKey(CourseElement, on_delete=models.CASCADE)
    status = models.CharField(max_length=50, default='not_started', choices=status)
    last_accessed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        # Ensure a user cannot have multiple progress records for the same course element
        unique_together = ('user', 'course_element') 


class CourseChatGroup(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    chat = models.OneToOneField('chat.GroupChat', on_delete=models.CASCADE)

