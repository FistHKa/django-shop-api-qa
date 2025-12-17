"""
Tests for Course model.

Covers:
    - __str__ returns title
    - ForeignKey to Category
    - Defaults: students_qty=0, reviews_qty=0; created_at set on create
    - Price validation:
        * non-negative (MinValueValidator)
        * exactly two decimals are OK
        * >2 decimals -> ValidationError
        * exceeds max_digits (8,2) -> ValidationError
    - Ordering by -created_at
    - Batch creation via factory
"""

import pytest
from decimal import Decimal
from datetime import datetime
from django.core.exceptions import ValidationError
from shop.models import Course


@pytest.mark.django_db
def test_course_str(course_factory):
    """__str__ returns the course title."""
    course = course_factory(title="The Complete Guide for Business")
    assert str(course) == "The Complete Guide for Business"


@pytest.mark.django_db
def test_course_fk_to_category(course_factory, category_factory):
    """Course.category points to the provided Category."""
    category = category_factory(title='Marketing')
    course = course_factory(category=category)
    assert course.category.title == 'Marketing'


@pytest.mark.django_db
def test_course_default_counters(course_factory):
    """students_qty/reviews_qty default to 0."""
    course = course_factory()
    assert course.students_qty == 0
    assert course.reviews_qty == 0


@pytest.mark.django_db
def test_course_has_created_at(course_factory):
    """created_at is populated by auto_now_add."""
    course = course_factory()
    assert course.created_at is not None
    assert isinstance(course.created_at, datetime)


@pytest.mark.django_db
def test_course_price_cannot_be_negative(category_factory):
    """MinValueValidator(0.00) rejects negative price."""
    category = category_factory()
    course = Course(title='Python', price=Decimal(
        '-0.01'), category=category)  # do not save
    with pytest.raises(ValidationError) as exc:
        course.full_clean()  # triggers field validators
    assert 'price' in exc.value.message_dict


@pytest.mark.django_db
def test_course_price_with_two_decimals_is_accepted(course_factory):
    """Two decimal places are accepted and stored as Decimal."""
    course = course_factory(price=Decimal('99.99'))
    assert course.price == Decimal('99.99')


@pytest.mark.django_db
def test_course_price_with_more_than_two_decimals_is_rejected(category_factory):
    """More than 2 decimal places is rejected (DecimalField(decimal_places=2))."""
    category = category_factory()
    course = Course(title='Python', price=Decimal('99.999'), category=category)
    with pytest.raises(ValidationError) as exc:
        course.full_clean()
    assert 'price' in exc.value.message_dict


@pytest.mark.django_db
def test_course_price_exceeding_max_digits_is_rejected(category_factory):
    """Upper bound is 999,999.99; 1,000,000.00 should fail validation."""
    category = category_factory()
    course = Course(title='Python', price=Decimal(
        '1000000.00'), category=category)
    with pytest.raises(ValidationError) as exc:
        course.full_clean()
    assert 'price' in exc.value.message_dict


@pytest.mark.django_db
def test_course_ordering_latest_first(course_factory):
    """Meta.ordering = ('-created_at',) returns newest first."""
    older = course_factory(title='Old')
    newer = course_factory(title='New')
    assert list(Course.objects.all()) == [newer, older]


@pytest.mark.django_db
def test_course_batch_create(course_batch):
    """Factory batch creates expected amount (10)."""
    assert Course.objects.count() == 10
