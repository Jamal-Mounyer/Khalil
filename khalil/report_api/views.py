from django.shortcuts import render, redirect
from .models import Report
from .serializers import ReportSerializer
from rest_framework import generics

# Create your views here.
class ReportList(generics.ListCreateAPIView):
    queryset = Report.objects.all()
    serializer_class = ReportSerializer


class ReportDetail(generics.RetrieveDestroyAPIView):
    queryset = Report.objects.all()
    serializer_class = ReportSerializer