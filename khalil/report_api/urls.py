from django.urls import path
from .views import ReportDetail, ReportList

app_name = 'report_api'

urlpatterns = [
    path('<int:pk>/', ReportDetail.as_view(), name='detailcreate'),
    path('', ReportList.as_view(), name='listcreate'),
]