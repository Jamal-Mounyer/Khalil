from rest_framework import serializers
from .models import *

class CourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = ('id', 'title', 'description', 'created_at', 'last_updated_at')
        read_only_fields = ['id', 'created_at', 'last_updated_at']


class ElementSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = CourseElement
        fields = ('id', 'course', 'title', 'type', 'created_at', 'url', 
                  'duration', 'position_index', 'brief_description')
        read_only_fields = ['id', 'created_at']
        
class CourseEnrollmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = CourseEnrollment
        fields = ('__all__')


class CourseChatGroupSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source='course.title', read_only=True)
    group_name = serializers.CharField(source='chat.group_name', read_only=True)
    
    class Meta:
        model = CourseChatGroup
        fields = ('id', 'course', 'course_title', 'chat', 'group_name')
        read_only_fields = ('id',)

