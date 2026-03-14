from django.urls import path
from .views import CourseList, CourseDetail, ElementList, ElementDetail,EnrollUser, UnEnrollUser, MyEnrollmentsList

app_name = 'course_api'

urlpatterns = [
    path('', CourseList.as_view(), name='list_create_course'),
    path('<int:pk>/', CourseDetail.as_view(), name = 'detail_remove_update_course'),
    path('element/', ElementList.as_view(), name='list_create_element'),
    path('element/<int:pk>/', ElementDetail.as_view(), name='detail_remove_update_element'),
    path('<int:pk>/enroll/', EnrollUser.as_view(), name = 'enroll_user'),
    path('<int:pk>/unenroll/', UnEnrollUser.as_view(), name = 'unenroll_user'),
    path('my-enrollments/', MyEnrollmentsList.as_view(), name = 'list_user_enrollments'),
]