from rest_framework import serializers
from .models import *

class CourseSerializer(serializers.ModelSerializer):
    thumbnail = serializers.ImageField(required=False, allow_null=True, use_url=True)
    thumbnail_url = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = ('id', 'title', 'description', 'created_at', 'last_updated_at', 'thumbnail', 'thumbnail_url')
        read_only_fields = ['id', 'created_at', 'last_updated_at', 'thumbnail_url']

    def get_thumbnail_url(self, obj):
        request = self.context.get('request')
        if obj.thumbnail:
            return request.build_absolute_uri(obj.thumbnail.url) if request else obj.thumbnail.url
        return None


class ElementSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = CourseElement
        fields = ('id', 'course', 'title', 'type', 'created_at', 'url', 
                  'duration', 'position_index', 'brief_description')
        read_only_fields = ['id', 'created_at']
        
class CourseEnrollmentSerializer(serializers.ModelSerializer):
    progress_percentage = serializers.SerializerMethodField()

    class Meta:
        model = CourseEnrollment
        fields = ('id', 'user', 'course', 'last_accessed_at', 'enrolled_at', 'progress_percentage')
        read_only_fields = ('id', 'progress_percentage')

    def get_progress_percentage(self, obj):
        total_elements = CourseElement.objects.filter(course=obj.course).count()
        if total_elements == 0:
            return 0.0

        finished_elements = CourseElementProgress.objects.filter(
            user=obj.user,
            course_element__course=obj.course,
            status='finished'
        ).count()

        return round((finished_elements / total_elements) * 100, 2)


class CourseElementProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = CourseElementProgress
        fields = ('id', 'user', 'course_element', 'status', 'last_accessed_at')
        read_only_fields = ('id', 'user', 'course_element')


class CourseChatGroupSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source='course.title', read_only=True)
    group_name = serializers.CharField(source='chat.group_name', read_only=True)
    
    class Meta:
        model = CourseChatGroup
        fields = ('id', 'course', 'course_title', 'chat', 'group_name')
        read_only_fields = ('id',)

