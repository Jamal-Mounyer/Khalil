from django.shortcuts import render
from .models import Course, CourseElement, CourseEnrollment
from .serializers import CourseSerializer, ElementSerializer, CourseEnrollmentSerializer
from rest_framework import generics
from rest_framework.views import APIView
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework import status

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

class EnrollUser(APIView):
    serializer_class = CourseEnrollmentSerializer

    def post(self, request: Request, pk):
        user_id = request.user.id
        
        serializer = self.serializer_class(data = {"user": user_id, "course": pk})

        serializer.is_valid()
        serializer.save()
        
        return Response({"message": "Enrolled successfully"})
        

class UnEnrollUser(APIView):
    
    def delete(self, request: Request, pk):
        user = request.user
        enrollment_instance = CourseEnrollment.objects.filter(user = user, course = pk)

        if enrollment_instance.exists():
            enrollment_instance.delete()

            return Response({"message": "Unenrolled successfully"})

        else:
            return Response(
                {"error": "You are not enrolled in this course"},
                status=status.HTTP_400_BAD_REQUEST
            )
        

class MyEnrollmentsList(APIView):
    serializer_class = CourseEnrollmentSerializer

    def get(self, request: Request):
        user = request.user
        enrollments = CourseEnrollment.objects.filter(user = user)

        serializer = self.serializer_class(enrollments, many = True)

        return Response(serializer.data)