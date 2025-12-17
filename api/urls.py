"""
API URL configuration.

- Namespace: `api`
- Version prefix: `/api/v1/`
- Routes:
    * `/api/v1/users/`      -> users (admin only)
    * `/api/v1/categories/` -> categories (read-only)
    * `/api/v1/courses/`    -> courses (CRUD + filtering)
- Docs: `/api/v1/schema/` (OpenAPI), `/api/v1/docs/` (Swagger UI) 
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CategoryListAPIView, CourseListCreateAPIView, UserViewSet
from rest_framework.authtoken.views import obtain_auth_token
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView
)

app_name = 'api'

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='users')
router.register(r'categories', CategoryListAPIView, basename='categories')
router.register(r'courses', CourseListCreateAPIView, basename='courses')

urlpatterns = [
    path('v1/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('v1/docs/', SpectacularSwaggerView.as_view(url_name='api:schema'),
         name='docs'),

    path('v1/', include(router.urls)),  # API version
    path('v1/token-auth/', obtain_auth_token, name='api-token-auth'),
]
