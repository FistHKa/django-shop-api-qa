"""
Tests for CartItem model.

Covers:
- __str__ format
- Defaults (quantity=1)
- ForeignKeys & relationships (user, course, category)
- DataBase uniqueness (one course per user) -> IntegrityError
- Quantity boundaries: invalid [0, 6] rejected; edge [1, 5] accepted
- subtotal calculation (price * qty, 2 decimals)
- on_delete=CASCADE for user/course
"""

import pytest
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from shop.models import CartItem


@pytest.mark.django_db
def test_cart_item_str(user, course_factory):
    """__str__ returns - '<username> - <course_title> (<qty>)'."""
    course = course_factory(title='Python Basics')
    cart_item = CartItem.objects.create(user=user, course=course, quantity=2)
    expected_str = f"{user.username} - {course.title} ({cart_item.quantity})"
    assert str(cart_item) == expected_str


@pytest.mark.django_db
def test_cart_item_default_qty(user, course_factory):
    """Default quantity equals 1."""
    course = course_factory()
    cart_item = CartItem.objects.create(user=user, course=course)
    assert cart_item.quantity == 1


@pytest.mark.django_db
def test_cart_item_unique_per_user_and_course(user, course_factory):
    """(user, course) must be unique (UniqueConstraint)."""
    course = course_factory()
    CartItem.objects.create(user=user, course=course, quantity=1)
    with pytest.raises(IntegrityError):
        CartItem.objects.create(user=user, course=course, quantity=2)


@pytest.mark.django_db
@pytest.mark.parametrize('bad_qty', [0, 6])
def test_cart_item_quantity_field_validators(user, course_factory, bad_qty):
    """Quantity must be in [1..5] (field validators + check constraint)."""
    course = course_factory()
    cart_item = CartItem(user=user, course=course, quantity=bad_qty)
    with pytest.raises(ValidationError):
        cart_item.full_clean()  # triggers Min/Max validators before saving


@pytest.mark.django_db
@pytest.mark.parametrize("ok_qty", [1, 5])
def test_cart_item_quantity_accepts_edge_bounds(user, course_factory, ok_qty):
    """Edge values 1 and 5 pass validation."""
    course = course_factory()
    cart_item = CartItem(user=user, course=course, quantity=ok_qty)
    cart_item.full_clean()
    cart_item.save()
    assert CartItem.objects.filter(pk=cart_item.pk, quantity=ok_qty).exists()


@pytest.mark.django_db
def test_cart_item_subtotal(user, course_factory):
    """subtotal returns price * quantity rounded to 2 decimals."""
    course = course_factory(price=Decimal('19.99'))
    cart_item = CartItem.objects.create(user=user, course=course, quantity=3)
    assert cart_item.subtotal == Decimal('59.97')


@pytest.mark.django_db
def test_cart_item_cascade_delete_when_course_removed(user, course_factory):
    """Deleting the Course removes related cart items (on_delete=CASCADE)."""
    course = course_factory()
    CartItem.objects.create(user=user, course=course, quantity=1)
    course.delete()
    assert CartItem.objects.count() == 0


@pytest.mark.django_db
def test_cart_item_cascade_delete_when_user_removed(user, course_factory):
    """Deleting the User removes related cart items (on_delete=CASCADE)."""
    course = course_factory()
    CartItem.objects.create(user=user, course=course, quantity=1)
    user.delete()
    assert CartItem.objects.count() == 0


@pytest.mark.django_db
def test_cart_item_user_and_course_relationships(user, course_factory, category_factory):
    """ForeignKeys point to the expected objects (and nested category)."""
    category = category_factory(title='Programming')
    course = course_factory(
        title='Python Basics', price=Decimal('76.44'), category=category)
    cart_item = CartItem.objects.create(user=user, course=course, quantity=3)

    assert cart_item.user.username == user.username
    assert cart_item.course.title == 'Python Basics'
    assert cart_item.course.price == Decimal('76.44')
    assert cart_item.course.category.title == 'Programming'
