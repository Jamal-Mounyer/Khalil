from django.urls import path, include
from .views import *
from rest_framework_simplejwt.views import TokenRefreshView, TokenBlacklistView, TokenObtainPairView


app_name = 'accounts'

urlpatterns = [
    # path('', include('rest_framework.urls', namespace='rest_framework')),
    path('register/', NormalCustomUserCreate.as_view(), name='create_user'),
    path('logout/', TokenBlacklistView.as_view(), name = 'logout'),
    path('token/', NormalUserLogin.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('', AccountList.as_view(), name = 'list_account'),
    path('search/', UserSearch.as_view(), name='user_search'),
    path('my-account/', AccountDetailUpdateDestroy.as_view(), name = 'detail_destroy_update_account'),
    path('my-account/settings/', AccountSettingsRetrieveUpdate.as_view()),
    path('user/<int:pk>/', PublicUserDetail.as_view(), name='public_user_detail'),
    path('<int:pk>/', AccountDetail.as_view(), name = 'detail_account_for_admin'),
    path('contact-list/', ContactListListCreate.as_view()),
    path('block-list/', BlockListListCreate.as_view()),
    path('block-list/<int:blocked_user_id>/', BlockListDestroy.as_view()),
    path('certification/request/', CertificationRequestListCreate.as_view()),
    path('certification/request/<int:pk>/review/', CertificationRequestReview.as_view()),
    path('user/<int:user_id>/downgrade/', UserDowngradeView.as_view()),
    path("forgot-password/", ForgotPasswordView.as_view()),
    path("reset-password/", ResetPasswordView.as_view()),
]