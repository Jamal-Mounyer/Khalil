from .models import *
from .serializers import *
from rest_framework import generics
from rest_framework.views import APIView
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAdminUser, SAFE_METHODS, BasePermission, IsAuthenticated
from rest_framework.exceptions import NotFound, PermissionDenied
from django.utils import timezone
from chat.models import GroupChat, GroupSettings, GroupMember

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


class CourseElements(generics.ListAPIView):
    permission_classes = [IsAuthenticated | ReadOnly]
    serializer_class = ElementSerializer

    def get_queryset(self):
        return CourseElement.objects.filter(course = self.kwargs.get('pk'))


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
        

class MyEnrollmentsList(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CourseEnrollmentSerializer

    def get_queryset(self):
        return CourseEnrollment.objects.filter(user = self.request.user)
    # def get(self, request: Request):
    #     user = request.user
    #     enrollments = CourseEnrollment.objects.filter(user = user)

    #     serializer = self.serializer_class(enrollments, many = True)

    #     return Response(serializer.data)


# Course Chat Group Views
class IsCertifiedUser(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'cu'


class CourseChatGroupListCreate(generics.ListCreateAPIView):
    permission_classes = [IsCertifiedUser | ReadOnly]
    serializer_class = CourseChatGroupSerializer
    
    def get_queryset(self):
        queryset = CourseChatGroup.objects.select_related('course', 'chat').all()
        course_id = self.request.query_params.get('course')
        if course_id:
            queryset = queryset.filter(course_id=course_id)
        return queryset
    
    def post(self, request: Request):
        course_id = request.data.get('course')
        
        if not course_id:
            return Response(
                {"error": "course is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            course = Course.objects.get(id=course_id)
        except Course.DoesNotExist:
            return Response(
                {"error": "Course not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        
        group_chat = GroupChat.objects.create(
            created_by=request.user,
            type='course group',
            group_name=f"{course.title} Discussion" if not request.data.get('group_name') else str(request.data.get('group_name'))
        )
        
        GroupSettings.objects.create(group=group_chat)
        
        GroupMember.objects.create(
            user=request.user,
            chat=group_chat,
            role='group admin'
        )
        
        course_chat_group = CourseChatGroup.objects.create(
            course=course,
            chat=group_chat
        )
        
        serializer = CourseChatGroupSerializer(course_chat_group)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ElementProgress(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CourseElementProgressSerializer

    def get_progress(self, user, element_pk):
        try:
            element = CourseElement.objects.get(pk=element_pk)
        except CourseElement.DoesNotExist:
            raise NotFound('Course element not found.')

        if not CourseEnrollment.objects.filter(user=user, course=element.course).exists():
            raise PermissionDenied('You are not enrolled in this course.')

        progress, _ = CourseElementProgress.objects.get_or_create(
            user=user,
            course_element=element,
            defaults={'last_accessed_at': timezone.now()}
        )
        return progress

    def get(self, request: Request, pk):
        progress = self.get_progress(request.user, pk)
        serializer = self.serializer_class(progress, context={'request': request})
        return Response(serializer.data)

    def put(self, request: Request, pk):
        progress = self.get_progress(request.user, pk)
        serializer = self.serializer_class(progress, data=request.data, partial=True, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def patch(self, request: Request, pk):
        return self.put(request, pk)


