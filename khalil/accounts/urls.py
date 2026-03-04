from django.urls import path, include
from .views import NormalCustomUserCreate
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenBlacklistView


app_name = 'accounts'

urlpatterns = [
    # path('', include('rest_framework.urls', namespace='rest_framework')),
    path('register/', NormalCustomUserCreate.as_view(), name='create_user'),
    path('logout/', TokenBlacklistView.as_view(), name = 'logout'),
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]

