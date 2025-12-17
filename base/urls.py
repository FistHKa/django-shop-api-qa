"""Base URL Configuration"""

from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    # Include all paths described in urls.py for the shop in this app
    path('', include('shop.urls')),  # Located on the Home Page
    path('api/', include(('api.urls', 'api'), namespace='api')),
    path('users/', include('users.urls')),
]
