from django.urls import path
from .views import CourseList, CourseDetail

app_name = 'course_api'

urlpatterns = [
    path('', CourseList.as_view(), name='listcreate'),
    path('<int:pk>/', CourseDetail.as_view(), name = 'detailcreate'),
]