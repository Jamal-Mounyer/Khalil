from django.shortcuts import render, redirect
from django.http import HttpRequest
from .forms import ReportForm
from .models import Report

# Create your views here.
def send_report(request:HttpRequest):
    if request.method == 'POST':
        form = ReportForm(request.POST)
        if form.is_valid():
            report:Report = form.save(commit=False)
            report.created_by = request.user
            report.save()
    
    return render(request=request, template_name='reports/index.html', context={'form': ReportForm()})