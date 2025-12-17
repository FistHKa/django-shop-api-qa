"""
API views for the shop application.

Versioned under /api/v1/.

Endpoints:
- /api/v1/users/            -> list users (admin only)
- /api/v1/categories/       -> list/retrieve categories (read-only)
- /api/v1/courses/          -> list/create/update/delete courses (with filtering)

Example (filtering):
    GET /api/v1/courses/?category=1&price_min=25&price_max=120
"""

from rest_framework import viewsets, serializers
from django.db.models import QuerySet
from rest_framework.permissions import IsAdminUser
from django.contrib.auth.models import User
from django_filters.rest_framework import DjangoFilterBackend
from shop.models import Category, Course
from .serializers import CategorySerializer, CourseSerializer
from .authentication import ReadOnlyOrAuthenticated, IsAdminOrReadOnly
from .filters import CourseFilter
from rest_framework.filters import SearchFilter, OrderingFilter


class UserAdminSerializer(serializers.ModelSerializer):
    """Minimal fields for admin listing."""
    class Meta:
        model = User
        fields = ('id', 'username', 'email')


class UserViewSet(viewsets.ReadOnlyModelViewSet):
    """List/retrieve users (admin only)."""
    queryset = User.objects.order_by('id')
    serializer_class = UserAdminSerializer
    permission_classes = [IsAdminUser]


class CategoryListAPIView(viewsets.ModelViewSet):
    """
    Categories endpoint:
      - anyone can list/retrieve
      - only admins can create/update/delete
    """
    queryset = Category.objects.order_by('id')
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]


class CourseListCreateAPIView(viewsets.ModelViewSet):
    """
    API endpoint that allows courses to be viewed, created, updated, or deleted
    with filtering by category and price.

    GET:
    Retrieve a list of all courses. Supports filtering by category and price.

    POST:
    Create a new course. Authentication required.

    PUT/PATCH:
    Update an existing course. Authentication required.

    DELETE:
    Delete a course. Authentication required.

    Example:
        GET /api/v1/courses/?category=1&price_min=25&price_max=120
    """
    queryset: QuerySet[Course] = Course.objects.select_related(
        'category').all()
    serializer_class = CourseSerializer
    permission_classes = [ReadOnlyOrAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = CourseFilter
    search_fields = ['title']
    ordering_fields = ['price', 'created_at']
    ordering = ['-created_at']
