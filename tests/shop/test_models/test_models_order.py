"""
Tests for the Order model.

Covers:
    - __str__ format
    - ForeignKey to user (points to the provided user)
    - Default total_price (Decimal('0.00'))
    - on_delete=CASCADE (deleting a user removes their orders)
    - Ordering by '-created_at' (newest first)
    - get_total_price returns the cached snapshot (the `total_price` field)
"""

import pytest
from decimal import Decimal
from shop.models import Order


@pytest.mark.django_db
def test_order_str(user):
    """__str__ returns 'Order #<id> by <username>'."""
    order = Order.objects.create(user=user)
    assert str(order) == f"Order #{order.id} by {user.username}"


@pytest.mark.django_db
def test_order_user_relationship(user):
    """Order.user points to the provided user."""
    order = Order.objects.create(user=user)
    assert order.user == user


@pytest.mark.django_db
def test_order_default_total_price_is_zero(user):
    """total_price defaults to Decimal('0.00')."""
    order = Order.objects.create(user=user)
    assert order.total_price == Decimal('0.00')


@pytest.mark.django_db
def test_order_cascade_delete_with_user(user):
    """Deleting a user cascades and removes their orders (on_delete=CASCADE)."""
    Order.objects.create(user=user)
    assert Order.objects.count() == 1

    user.delete()
    assert Order.objects.count() == 0


@pytest.mark.django_db
def test_order_ordering_latest_first(user_factory):
    """Meta.ordering = ('-created_at',) yields newest first."""
    u = user_factory()
    older = Order.objects.create(user=u)
    newer = Order.objects.create(user=u)
    assert list(Order.objects.all()) == [newer, older]


@pytest.mark.django_db
def test_order_get_total_price_returns_snapshot_value(user):
    """
    get_total_price returns the cached snapshot (total_price field).

    In production this value is calculated during checkout and saved
    to the order; here we emulate that by setting it directly.
    """
    order = Order.objects.create(user=user)
    order.total_price = Decimal('232.88')
    order.save(update_fields=['total_price'])

    # get_total_price must return the stored snapshot
    assert order.get_total_price() == Decimal('232.88')
