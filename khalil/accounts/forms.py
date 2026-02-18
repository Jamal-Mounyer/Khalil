from django import forms
from django.contrib.auth.forms import UserCreationForm
from accounts.models import CustomUser

class RegisterForm(UserCreationForm):
    
    class Meta:
        model = CustomUser
        fields = ['username', 'email', 'password1', 'password2', 'first_name', 'mid_name', 
                  'last_name', 'gender', 'dob', 'phone_number', 'username']