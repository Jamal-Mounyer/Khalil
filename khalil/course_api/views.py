from django.shortcuts import render
from .models import Course, CourseElement
from .serializers import CourseSerializer, ElementSerializer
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