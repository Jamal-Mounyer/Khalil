from .models import Course, CourseElement, CourseEnrollment
from .serializers import CourseSerializer, ElementSerializer, CourseEnrollmentSerializer
from rest_framework import generics
from rest_framework.views import APIView
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAdminUser, SAFE_METHODS, BasePermission, IsAuthenticated

# Create your views here.
class ReadOnly(BasePermission):
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS

class CourseList(generics.ListCreateAPIView):
    permission_classes = [IsAdminUser | ReadOnly]
    queryset = Course.objects.all()
    serializer_class = CourseSerializer

class CourseDetail(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdminUser | ReadOnly]
    queryset = Course.objects.all()
    serializer_class = CourseSerializer


class ElementList(generics.ListCreateAPIView):
    permission_classes = [IsAdminUser | ReadOnly]
    queryset = CourseElement.objects.all()
    serializer_class = ElementSerializer


class ElementDetail(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdminUser | ReadOnly]
    queryset = CourseElement.objects.all()
    serializer_class = ElementSerializer

class EnrollUser(APIView):
    serializer_class = CourseEnrollmentSerializer

    def post(self, request: Request, pk):
        user_id = request.user.id

        if not Course.objects.filter(id = pk).exists():
            return Response(status=status.HTTP_404_NOT_FOUND)

        if CourseEnrollment.objects.filter(user = user_id, course = pk).exists():
            return Response({"error": "You already enrolled in this course."}, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = self.serializer_class(data = {"user": user_id, "course": pk})

        serializer.is_valid()
        serializer.save()
        
        return Response({"message": "Enrolled successfully"}, status=status.HTTP_201_CREATED)
        

class UnEnrollUser(APIView):
    
    def delete(self, request: Request, pk):
        user = request.user
        enrollment_instance = CourseEnrollment.objects.filter(user = user, course = pk)

        if enrollment_instance.exists():
            enrollment_instance.delete()

            return Response({"message": "Unenrolled successfully"}, status= status.HTTP_200_OK)

        else:
            return Response(
                {"error": "You are not enrolled in this course"},
                status=status.HTTP_400_BAD_REQUEST
            )
        

class MyEnrollmentsList(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CourseEnrollmentSerializer

    def get(self, request: Request):
        user = request.user
        enrollments = CourseEnrollment.objects.filter(user = user)

        serializer = self.serializer_class(enrollments, many = True)

        return Response(serializer.data)