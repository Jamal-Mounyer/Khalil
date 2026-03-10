from django.urls import path
from .views import CourseList, CourseDetail, ElementList, ElementDetail

app_name = 'course_api'

urlpatterns = [
    path('', CourseList.as_view(), name='list_create_course'),
    path('<int:pk>/', CourseDetail.as_view(), name = 'detail_remove_update_course'),
    path('element/', ElementList.as_view(), name='list_create_element'),
    path('element/<int:pk>/', ElementDetail.as_view(), name='detail_remove_update_element'),
]