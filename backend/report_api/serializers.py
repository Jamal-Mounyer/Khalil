from rest_framework import serializers
from .models import Report

class ReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Report
        fields = ('id', 'created_by', 'created_at', 'type', 'title', 'content')
        read_only_fields = ['id', 'created_at', 'created_by']
