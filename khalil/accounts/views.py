from django.shortcuts import render, redirect
from .models import CustomUser
from django.contrib.auth import login, authenticate, logout
from .forms import RegisterForm
from django.http import HttpResponse

# Create your views here.
def sign_up(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user : CustomUser = form.save()
            user.role = 'nu'
            user.save()
            login(request=request, user=user)
            return redirect('/home')
    else:
        form = RegisterForm()
    
    return render(request=request, template_name='registration/sign_up.html', context={'form':form})