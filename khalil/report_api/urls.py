from django.urls import path
from .views import ReportDetail, ReportList

app_name = 'report_api'

urlpatterns = [
    path('<int:pk>/', ReportDetail.as_view(), name='detailcreate'),
    # can query based on one or more report types
    path('', ReportList.as_view(), name='listcreate'),
]