from datetime import datetime, timedelta
from django.conf import settings
from .models import CustomUser
from rest_framework_simplejwt.tokens import AccessToken


def create_reset_token(user: CustomUser):
    token = AccessToken()

    token['user_id'] = user.id
    token['type'] = 'password_reset'
    token.set_exp(lifetime=timedelta(minutes=15))

    return str(token)