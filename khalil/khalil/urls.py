"""
URL configuration for khalil project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static



urlpatterns = [
    path('admin/', admin.site.urls),
    # path('', include('django.contrib.auth.urls')),
    path('api/accounts/', include('accounts.urls', namespace='accounts')),
    path('api/report/', include('report_api.urls', namespace='report_api'), ),
    path('api/course/', include('course_api.urls', namespace='course_api')),
    path('api/chat/', include('chat.urls',)),
    path('api/chatbot/', include('chatbot.urls',)),
    
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
