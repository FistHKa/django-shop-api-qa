"""
Serializers for the API.

Serializers for Category and Course. Course uses a category ID
for writes and provides nested category details for reads.
"""

from rest_framework import serializers
from shop.models import Category, Course
from decimal import Decimal


class CategorySerializer(serializers.ModelSerializer):
    """
    Serialize Category with minimal fields for list/detail and nesting.

    Fields:
        id (int): Primary key.
        title (str): Category title.
    """

    class Meta:
        model = Category
        fields = ['id', 'title']


class CourseSerializer(serializers.ModelSerializer):
    """
    Serialize Course with a writable category ID and nested read-only details.

    - `category` is a writable primary-key field (client sends category ID).
    - `category_detail` is a read-only nested object derived from `category`.
    - `students_qty` is a read-only (maintained by the server after purchases).

    Example:
        Read (GET):
            {
            "id": 6,
            "title": "Python guide",
            "price": "129.99",
            "students_qty": 45,
            "category": 1,
            "category_detail": {"id": 1, "title": "Programming"}
            }

        Write (POST/PUT/PATCH):
            {
            "title": "Python guide",
            "price": "129.99",
            "category": 1,
            }
    """

    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all())
    category_detail = CategorySerializer(source='category', read_only=True)

    class Meta:
        model = Course
        fields = ['id', 'title', 'price', 'students_qty',
                  'category', 'category_detail']
        read_only_fields = ['students_qty', 'category_detail']

    def validate_title(self, value: str) -> str:
        """
        Ensure that the title is not empty or whitespace-only.

        Args:
            value: Submitted course title.

        Returns:
            The cleaned title.

        Raises:
            serializers.ValidationError: If title is empty or whitespace-only.
        """
        if not value or not value.strip():
            raise serializers.ValidationError("Title cannot be empty.")
        return value

    def validate_price(self, value: Decimal) -> Decimal:
        """
        Ensure that the price is non-negative.

        Args:
            value: Parsed price from request.

        Returns:
            Validated price.

        Raises:
            serializers.ValidationError: If price is negative.
        """
        if value < 0:
            raise serializers.ValidationError(
                "Price must be greater than or equal to 0.")
        return value
