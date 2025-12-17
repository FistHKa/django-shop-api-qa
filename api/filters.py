"""
Custom filters for the API.

This module contains filters used to select courses by category and by
price range via query parameters in Django REST Framework.

Example:
    API request:
        GET /api/v1/courses/?category=1&price_min=20&price_max=120
    
    In code:
        queryset = Course.objects.all()
        filters = {'category': 1, 'price_min': 20, 'price_max': 120}
        result = CourseFilter(filters, queryset=queryset).qs    
"""

import django_filters
from shop.models import Course, Category
from django.db.models import QuerySet


class CourseFilter(django_filters.FilterSet):
    """
    Filter courses by category and price range.

    This filter allows API clients to filter the list of courses by:
        - category ID
        - minimum price
        - maximum price

    Attributes:
        category (NumberFilter): Filters courses by category ID.
        price_min (NumberFilter): Filters courses with price >= given value.
        price_max (NumberFilter): Filters courses with price <= given value.
    """

    category = django_filters.NumberFilter(method='filter_category')
    price_min = django_filters.NumberFilter(
        field_name='price', lookup_expr='gte')
    price_max = django_filters.NumberFilter(
        field_name='price', lookup_expr='lte')

    class Meta:
        model = Course
        fields = ['category', 'price', 'price_min', 'price_max']

    def filter_category(self, queryset: QuerySet[Course], name: str, value: int) -> QuerySet[Course]:
        """
        Filter courses by category ID if the category exists.

        Args:
            queryset: Initial queryset of courses.
            name: Filter name ("category").
            value: Category ID.

        Returns:
            Filtered queryset, or an empty queryset if the category does not exist.
        """
        if not Category.objects.filter(pk=value).exists():
            return queryset.none()
        return queryset.filter(category_id=value)
