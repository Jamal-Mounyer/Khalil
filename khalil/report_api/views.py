from django.shortcuts import render, redirect
from .models import Report
from .serializers import ReportSerializer
from rest_framework import generics
from rest_framework.response import Response

# Create your views here.
class ReportList(generics.ListCreateAPIView):
    queryset = Report.objects.all()
    serializer_class = ReportSerializer

    def get(self, request, *args, **kwargs):
        types = request.GET.getlist('type')

        if types:
            reports = Report.objects.filter(type__in=types)
        
        else:
            reports = Report.objects.all()

        serializer = ReportSerializer(reports, many = True)

        return Response(serializer.data)


class ReportDetail(generics.RetrieveDestroyAPIView):
    queryset = Report.objects.all()
    serializer_class = ReportSerializer