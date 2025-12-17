"""
Tests for the OrderItem model.

Covers:
    - __str__: uses the snapshot title ("<course_title> x <qty>")
    - Default values (course_title="(deleted)", course_price=0.00, quantity=1)
    - Deletions:
        * Course -> SET_NULL (snapshots remain intact)
        * Order  -> CASCADE (items are removed)
    - Validation: quantity >= 1; course_price >= 0.00
    - Relations & ordering: related_name="items"; newest first (('-id',))
    - Integration: catalog price changes do NOT affect stored snapshots
"""

import pytest
from decimal import Decimal, ROUND_HALF_UP
from django.core.exceptions import ValidationError
from shop.models import Order, OrderItem


# ---------- basic behavior ----------

@pytest.mark.django_db
def test_order_item_creation_uses_snapshots(user, course_factory):
    """OrderItem stores snapshot fields taken at creation time."""
    course = course_factory(title="Python Basics", price=Decimal('59.76'))
    order = Order.objects.create(user=user)

    item = OrderItem.objects.create(
        order=order,
        course=course,
        course_title=course.title,  # snapshot
        course_price=course.price,  # snapshot
        quantity=2
    )

    assert item.course_title == "Python Basics"
    assert item.course_price == Decimal('59.76')
    assert item.quantity == 2
    assert item.order == order
    assert item.course == course


@pytest.mark.django_db
def test_order_item_defaults(user):
    """If no course/snapshots passed, defaults are applied."""
    order = Order.objects.create(user=user)
    item = OrderItem.objects.create(order=order)

    assert item.course is None
    assert item.course_title == '(deleted)'
    assert item.course_price == Decimal('0.00')
    assert item.quantity == 1


@pytest.mark.django_db
def test_order_item_str_uses_snapshot_title(user, course_factory):
    """__str__ returns '<course_title> x <quantity>' (uses snapshot title)."""
    order = Order.objects.create(user=user)
    course = course_factory(title="Python Basics", price=Decimal('79.44'))

    item = OrderItem.objects.create(
        order=order,
        course=course,
        course_title=course.title,   # snapshot
        course_price=course.price,   # snapshot
        quantity=2,
    )
    assert str(item) == "Python Basics x 2"


# ---------- relations & deletion behaviors ----------

@pytest.mark.django_db
def test_order_item_course_set_null_keeps_snapshots(user, course_factory):
    """
    When Course is deleted, ForeignKey becomes NULL (SET_NULL),
    but snapshot fields remain intact.
    """
    course = course_factory(title="Python Basics", price=Decimal('59.76'))
    order = Order.objects.create(user=user)

    item = OrderItem.objects.create(
        order=order,
        course=course,
        course_title=course.title,
        course_price=course.price,
        quantity=1,
    )

    course.delete()
    item.refresh_from_db()

    assert item.course is None
    assert item.course_title == "Python Basics"
    assert item.course_price == Decimal('59.76')


@pytest.mark.django_db
def test_order_delete_cascades_items(user, course_factory):
    """Deleting Order removes its OrderItem rows (on_delete=CASCADE)."""
    course = course_factory()
    order = Order.objects.create(user=user)

    OrderItem.objects.create(order=order, course=course, quantity=1)
    OrderItem.objects.create(order=order, course=course, quantity=2)

    order.delete()
    assert OrderItem.objects.count() == 0


# ---------- validation ----------

@pytest.mark.django_db
@pytest.mark.parametrize('bad_qty', [0, -1])
def test_order_item_quantity_validator(bad_qty, user, course_factory):
    """quantity must be >= 1 (MinValueValidator)."""
    course = course_factory()
    order = Order.objects.create(user=user)

    item = OrderItem(order=order, course=course, quantity=bad_qty)
    with pytest.raises(ValidationError):
        item.full_clean()  # triggers field validators


@pytest.mark.django_db
def test_order_item_price_non_negative(user):
    """course_price snapshot cannot be negative (MinValueValidator(0.00))."""
    order = Order.objects.create(user=user)

    item = OrderItem(
        order=order,
        course=None,
        course_title="Python Basics",
        course_price=Decimal('-0.01'),
        quantity=1,
    )
    with pytest.raises(ValidationError):
        item.full_clean()


# ---------- related_name & ordering ----------

@pytest.mark.django_db
def test_order_items_related_name_and_ordering(user, course_factory):
    """
    related_name='items' works and Meta.ordering = ('-id',) 
    returns newest first.
    """
    course = course_factory()
    order = Order.objects.create(user=user)

    item_1 = OrderItem.objects.create(order=order, course=course, quantity=1)
    item_2 = OrderItem.objects.create(order=order, course=course, quantity=2)
    item_3 = OrderItem.objects.create(order=order, course=course, quantity=3)

    assert order.items.count() == 3

    items = list(order.items.all())
    assert items == [item_3, item_2, item_1]

    ids = list(order.items.values_list('id', flat=True))
    assert ids == [item_3.id, item_2.id, item_1.id]  # newest first


# ---------- integration: snapshot vs. catalog changes ----------

@pytest.mark.django_db
def test_snapshot_ignores_later_course_price_changes(user, course_factory):
    """
    get_total_price returns cached snapshot (total_price field).
    Integration: changing Course.price after the item was created
    must NOT affect stored snapshots (course_price and final total).
    """
    course_1 = course_factory(price=Decimal('79.44'))
    course_2 = course_factory(price=Decimal('74.00'))
    order = Order.objects.create(user=user)

    oi1 = OrderItem.objects.create(
        order=order,
        course=course_1,
        course_title=course_1.title,
        course_price=course_1.price,
        quantity=2
    )
    oi2 = OrderItem.objects.create(
        order=order,
        course=course_2,
        course_title=course_2.title,
        course_price=course_2.price,
        quantity=1
    )

    expected = (oi1.course_price * oi1.quantity) + \
        (oi2.course_price * oi2.quantity)
    expected = expected.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    order.total_price = expected
    order.save(update_fields=['total_price'])

    order.refresh_from_db()
    assert order.get_total_price() == expected  # 232.88

    course_1.price = Decimal('100.99')
    course_1.save(update_fields=['price'])

    oi1.refresh_from_db()
    order.refresh_from_db()

    assert oi1.course_price == Decimal('79.44')   # snapshot unchanged
    assert order.total_price == expected          # snapshot total unchanged
