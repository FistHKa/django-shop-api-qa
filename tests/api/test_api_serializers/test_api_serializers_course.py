"""
Tests for `CourseSerializer`.

Covers:
    - Serialize a single instance (fields and nested detail).
    - Create with a writable PK `category`.
    - Reject invalid inputs (blank/whitespace title, negative price, missing category).
    - Enforce price precision (2 decimals allowed, >2 rejected).
    - Accept lower boundary price (0.00).
    - Enforce max_digits upper boundary (999,999.99 accepted; 1,000,000.00 rejected).
    - Update an existing instance (full update).
    - Update only provided fields with `partial=True` (PATCH).
    - Ignore read-only fields on write (`students_qty`).
    - Ignore unknown/extra fields.
"""

import pytest
from decimal import Decimal
from datetime import datetime
from api.serializers import CourseSerializer
from shop.models import Course


@pytest.mark.django_db
def test_api_course_serializer_instance(category_factory):
    """Serialize a single instance with expected fields and nested detail."""
    cat = category_factory(title='Programming')
    course = Course.objects.create(
        title='Python',
        price=Decimal('99.99'),
        category=cat,
    )

    data = CourseSerializer(course).data

    assert set(data.keys()) == {
        'id', 'title', 'price', 'students_qty', 'category', 'category_detail'
    }
    assert data['title'] == 'Python'
    assert data['price'] == '99.99'
    assert data['category'] == cat.id
    assert data['category_detail'] == {'id': cat.id, 'title': 'Programming'}


@pytest.mark.django_db
def test_api_course_serializer_creates_valid(category_factory):
    """Create a course from a valid payload (category by PrimaryKey)."""
    cat = category_factory(title='Programming')
    serializer = CourseSerializer(
        data={'title': "Python guide", 'price': '99.99', 'category': cat.id})

    assert serializer.is_valid(), serializer.errors

    course = serializer.save()
    assert course.title == "Python guide"
    assert course.price == Decimal('99.99')
    assert course.category == cat
    assert course.students_qty == 0                 # model default
    assert course.reviews_qty == 0                  # model default
    assert isinstance(course.created_at, datetime)  # auto_now_add

    data = CourseSerializer(course).data
    assert data['category_detail'] == {'id': cat.id, 'title': "Programming"}


@pytest.mark.django_db
@pytest.mark.parametrize(
    "payload, include_category, error_field",
    [
        # blank / whitespace title
        ({'title': '', 'price': '109.99'}, True, 'title'),
        ({'title': '   ', 'price': '109.99'}, True, 'title'),
        # negative price
        ({'title': 'Python', 'price': '-10.00'}, True, 'price'),
        # missing category
        ({'title': 'Python', 'price': '99.99'}, False, 'category'),
    ],
    ids=['blank-title', 'whitespace-title',
         'negative-price', 'missing-category'],
)
def test_api_course_serializer_rejects_invalid_inputs(
    category_factory, payload, include_category, error_field
):
    """Reject blank/whitespace title, negative price, or missing category."""
    payload = payload.copy()  # avoid mutating the param value
    if include_category:
        payload['category'] = category_factory().id

    serializer = CourseSerializer(data=payload)
    assert not serializer.is_valid()
    assert error_field in serializer.errors


@pytest.mark.django_db
def test_api_course_serializer_accepts_two_decimal_price(category_factory):
    """Accept prices with two decimal places."""
    cat = category_factory()
    serializer = CourseSerializer(
        data={'title': "Python guide", 'price': '100.99', 'category': cat.id})
    assert serializer.is_valid(), serializer.errors


@pytest.mark.django_db
def test_api_course_serializer_rejects_price_with_more_than_two_decimals(category_factory):
    """Reject prices with more than two decimal places."""
    cat = category_factory()
    serializer = CourseSerializer(
        data={'title': "Python guide", 'price': '190.9999', 'category': cat.id})
    assert not serializer.is_valid()
    assert 'price' in serializer.errors


@pytest.mark.django_db
def test_api_course_serializer_accepts_zero_price(category_factory):
    """Accept the lower boundary price `0.00`."""
    cat = category_factory()
    serializer = CourseSerializer(
        data={'title': "Python guide", 'price': '0.00', 'category': cat.id})
    assert serializer.is_valid(), serializer.errors

    obj = serializer.save()
    assert obj.price == Decimal('0.00')


@pytest.mark.django_db
def test_api_course_serializer_accepts_max_price_boundary(category_factory):
    """
    Accept the upper boundary for DecimalField(max_digits=8, decimal_places=2):
    999,999.99 (6 digits before + 2 after = 8 total).
    """
    cat = category_factory()
    serializer = CourseSerializer(
        data={'title': "Python guide", 'price': '999999.99', 'category': cat.id})
    assert serializer.is_valid(), serializer.errors

    obj = serializer.save()
    assert obj.price == Decimal('999999.99')


@pytest.mark.django_db
def test_api_course_serializer_rejects_price_exceeding_max_digits(category_factory):
    """
    Reject a price that exceeds max_digits=8
    (1,000,000.00 → 7 digits before + 2 after = 9).
    """
    cat = category_factory()
    serializer = CourseSerializer(
        data={'title': "Python guide", 'price': '1000000.00', 'category': cat.id})

    assert not serializer.is_valid()
    assert "price" in serializer.errors


@pytest.mark.django_db
def test_api_course_serializer_ignores_readonly_students_qty_on_write(category_factory):
    """Ignore client-provided `students_qty` (read-only field)."""
    cat = category_factory()
    serializer = CourseSerializer(
        data={
            'title': "Python guide",
            'price': '190.99',
            'category': cat.id,
            'students_qty': 999,  # should be ignored by serializer
        }
    )
    assert serializer.is_valid(), serializer.errors

    obj = serializer.save()
    assert obj.students_qty == 0  # model default


@pytest.mark.django_db
def test_api_course_serializer_partial_update_updates_only_price(category_factory):
    """Update only the provided field with `partial=True` (PATCH semantics)."""
    cat = category_factory()
    course = Course.objects.create(
        title="Old Python guide", price=Decimal('85.00'), category=cat
    )

    serializer = CourseSerializer(
        instance=course, data={'price': '99.99'}, partial=True)
    assert serializer.is_valid(), serializer.errors
    updated = serializer.save()

    assert updated.title == 'Old Python guide'
    assert updated.category == cat
    assert updated.price == Decimal('99.99')


@pytest.mark.django_db
def test_api_course_serializer_ignores_unknown_field(category_factory):
    """Ignore payloads with unknown/extra fields."""
    cat = category_factory()
    serializer = CourseSerializer(
        data={
            'title': "Python guide",
            'price': '190.99',
            'category': cat.id,
            'unknown_field': 'error',
        }
    )
    assert serializer.is_valid(), serializer.errors
    assert 'unknown_field' not in serializer.validated_data

    obj = serializer.save()
    assert obj.title == "Python guide"
    assert obj.price == Decimal('190.99')
    assert obj.category == cat


@pytest.mark.django_db
def test_api_course_serializer_updates_existing_instance(categories):
    """Update an existing course (full update, all required fields provided)."""
    old_cat, new_cat = categories
    course = Course.objects.create(
        title="Old guide", price=Decimal('69.00'), category=old_cat
    )

    payload = {'title': "New guide",
               'price': '100.99', 'category': new_cat.id}
    serializer = CourseSerializer(instance=course, data=payload)
    assert serializer.is_valid(), serializer.errors

    updated = serializer.save()
    assert Course.objects.count() == 1
    assert updated.pk == course.pk

    assert updated.title == "New guide"
    assert updated.price == Decimal("100.99")
    assert updated.category == new_cat

    assert updated.students_qty == 0        # Model default
    assert updated.reviews_qty == 0         # Model default
