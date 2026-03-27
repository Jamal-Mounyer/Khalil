from django.shortcuts import render, redirect
from .models import Report
from .serializers import ReportSerializer
from rest_framework import generics
from rest_framework.response import Response
from rest_framework.request import Request
from rest_framework.permissions import IsAdminUser, IsAuthenticated, DjangoModelPermissions

# Create your views here.

class CanCreateReport(DjangoModelPermissions):
    perms_map = {
        'GET': ['%(app_label)s.view_%(model_name)s'],
        'OPTIONS': [],
        'HEAD': [],
        'POST': ['%(app_label)s.add_%(model_name)s'],
        'PUT': ['%(app_label)s.change_%(model_name)s'],
        'PATCH': ['%(app_label)s.change_%(model_name)s'],
        'DELETE': ['%(app_label)s.delete_%(model_name)s'],
    }

class ReportList(generics.ListCreateAPIView):
    permission_classes = [IsAdminUser | CanCreateReport]
    queryset = Report.objects.all()
    serializer_class = ReportSerializer

    def perform_create(self, serializer):
        serializer.save(created_by = self.request.user)
        return super().perform_create(serializer)
    
    def get(self, request, *args, **kwargs):
        types = request.GET.getlist('type')

        if types:
            reports = Report.objects.filter(type__in=types)
        
        else:
            reports = Report.objects.all()

        serializer = ReportSerializer(reports, many = True)

        return Response(serializer.data)


class ReportDetail(generics.RetrieveDestroyAPIView):
    permission_classes = [IsAdminUser]
    queryset = Report.objects.all()
    serializer_class = ReportSerializer