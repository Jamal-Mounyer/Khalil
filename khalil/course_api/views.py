from django.shortcuts import render
from .models import Course, CourseElement, CourseEnrollment
from .serializers import CourseSerializer, ElementSerializer, CourseEnrollmentSerializer
from rest_framework import generics

# Create your views here.
class CourseList(generics.ListCreateAPIView):
    queryset = Course.objects.all()
    serializer_class = CourseSerializer

class CourseDetail(generics.RetrieveUpdateDestroyAPIView):
    queryset = Course.objects.all()
    serializer_class = CourseSerializer


class ElementList(generics.ListCreateAPIView):
    queryset = CourseElement.objects.all()
    serializer_class = ElementSerializer


class ElementDetail(generics.RetrieveUpdateDestroyAPIView):
    queryset = CourseElement.objects.all()
    serializer_class = ElementSerializer

# Under construction
class EnrollUser(generics.CreateAPIView):
    
    def post(self, request, *args, **kwargs):
        user_id = request.user
        course_id = kwargs['pk']
        return super().post(request, *args, **kwargs)
    
# Under construction
class UnEnrollUser(generics.CreateAPIView):
    pass