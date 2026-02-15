from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

class RegisterForm(UserCreationForm):
    # mid_name = forms.CharField(min_length=1, max_length=100, required=True)
    # gender = 
    # date_of_birth = 
    # phone_number = 
    # region = 
    # image_url = 
    
    class Meta:
        model = User
        fields = ['email', 'password1', 'password2', 'first_name', 'last_name', 
                  'username']