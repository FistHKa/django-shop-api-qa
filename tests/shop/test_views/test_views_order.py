"""
Test module for the order-related views in the shop application.

Covers:
    - Checkout: auth/anon access; context includes 'cart_items' and Decimal 'total_price';
      empty cart -> redirect to cart with warning.
    - Payment (GET/POST): GET renders with items or redirects on empty cart;
      POST creates Order + OrderItems with snapshot fields, stores Decimal total,
      increments Course.students_qty, clears CartItem, and redirects to success (PRG)
      with a success message.
    - Success page: access control (auth OK, anon -> login with ?next).
    - Order history: only current user's orders, newest first; anon -> login.
"""


import pytest
from decimal import Decimal, ROUND_HALF_UP
from urllib.parse import urlparse, parse_qs
from django.contrib.auth import REDIRECT_FIELD_NAME
from django.shortcuts import resolve_url
from django.urls import reverse
from shop.models import CartItem, Order, OrderItem
from datetime import timedelta
from django.utils import timezone


# ---------- checkout ----------

@pytest.mark.django_db
def test_checkout_view_with_items(web_auth_client, user, courses):
    """Authenticated user sees cart items and correct total price on checkout."""
    course_1 = courses[0]
    course_2 = courses[3]
    cart_item_1 = CartItem.objects.create(
        user=user, course=course_1, quantity=2)
    cart_item_2 = CartItem.objects.create(
        user=user, course=course_2, quantity=3)

    url = reverse('shop:checkout')
    response = web_auth_client.get(url)
    assert response.status_code == 200

    assert 'cart_items' in response.context
    assert 'total_price' in response.context
    cart_items = list(response.context['cart_items'])
    total_price = response.context['total_price']

    assert len(cart_items) == 2
    assert {item.id for item in cart_items} == {cart_item_1.id, cart_item_2.id}

    expected_subtotal_1 = (
        course_1.price * cart_item_1.quantity).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    expected_subtotal_2 = (
        course_2.price * cart_item_2.quantity).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    expected_total = (expected_subtotal_1 +
                      expected_subtotal_2).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    assert cart_items[0].subtotal == expected_subtotal_1
    assert cart_items[1].subtotal == expected_subtotal_2
    assert total_price == expected_total
    assert isinstance(total_price, Decimal)


@pytest.mark.django_db
def test_checkout_view_empty_redirects_to_cart_with_message(web_auth_client):
    """Empty cart -> redirect to cart with 'Your cart is empty' warning."""
    url = reverse('shop:checkout')
    response = web_auth_client.get(url, follow=True)

    # first is redirect to cart
    assert response.redirect_chain[0][1] == 302
    assert response.request['PATH_INFO'] == reverse('shop:view_cart')

    messages = [str(msg) for msg in response.context['messages']]
    assert any("Your cart is empty" in msg for msg in messages)


@pytest.mark.django_db
def test_checkout_requires_login(web_client):
    """Anonymous user is redirected to login when opening checkout."""
    url = reverse('shop:checkout')
    response = web_client.get(url)
    assert response.status_code == 302

    parsed = urlparse(response.url)
    assert parsed.path == resolve_url('users:login')
    queryset = parse_qs(parsed.query)
    assert queryset.get(REDIRECT_FIELD_NAME) == [url]


# ---------- payment (GET) ----------

@pytest.mark.django_db
def test_payment_view_get_with_items_renders(web_auth_client, user, courses):
    """GET with items renders payment page; no order is created."""
    CartItem.objects.create(user=user, course=courses[0], quantity=1)

    url = reverse('shop:payment_view')
    response = web_auth_client.get(url)
    assert response.status_code == 200

    assert Order.objects.filter(user=user).count() == 0
    assert 'shop/payment.html' in [t.name for t in response.templates]


@pytest.mark.django_db
def test_payment_view_get_empty_redirects_to_cart_with_message(web_auth_client):
    """GET with empty cart redirects to cart and shows warning."""
    url = reverse('shop:payment_view')
    response = web_auth_client.get(url, follow=True)

    assert response.redirect_chain[0][1] == 302
    assert response.request['PATH_INFO'] == reverse('shop:view_cart')

    messages = [str(msg) for msg in response.context['messages']]
    assert any("Your cart is empty" in msg for msg in messages)


@pytest.mark.django_db
def test_payment_view_get_requires_login(web_client):
    """Anonymous GET on payment page -> login with ?next."""
    url = reverse('shop:payment_view')
    response = web_client.get(url)
    assert response.status_code == 302

    parsed = urlparse(response.url)
    assert parsed.path == resolve_url('users:login')
    queryset = parse_qs(parsed.query)
    assert queryset.get(REDIRECT_FIELD_NAME) == [url]


# ---------- payment (POST) ----------

@pytest.mark.django_db
def test_payment_create_order_if_logged_in(web_auth_client, user, courses):
    """
    POST processes checkout:
    - creates Order and OrderItems with snapshot fields
    - stores Decimal total in Order.total_price
    - clears the user's CartItem rows
    - increments Course.students_qty atomically
    - redirects to the success page and shows a success message
    """
    course_1 = courses[0]
    course_2 = courses[3]
    cart_item_1 = CartItem.objects.create(
        user=user, course=course_1, quantity=2)
    cart_item_2 = CartItem.objects.create(
        user=user, course=course_2, quantity=3)

    url = reverse('shop:payment_view')
    response = web_auth_client.post(url, follow=True)

    assert response.redirect_chain[0][1] == 302
    assert response.request['PATH_INFO'] == reverse('shop:order_success')

    orders = Order.objects.filter(user=user)
    assert orders.count() == 1
    order = orders.first()

    # order items exist with snapshots
    order_item_1 = OrderItem.objects.get(order=order, course=course_1)
    order_item_2 = OrderItem.objects.get(order=order, course=course_2)
    assert order.items.count() == 2

    assert order_item_1 is not None
    assert order_item_1.quantity == cart_item_1.quantity
    assert order_item_1.course_price == course_1.price
    assert order_item_1.course_title == course_1.title

    assert order_item_2 is not None
    assert order_item_2.quantity == cart_item_2.quantity
    assert order_item_2.course_price == course_2.price
    assert order_item_2.course_title == course_2.title

    # total stored on order matches sum of snapshots
    sum_of_snapshots = (order_item_1.course_price * order_item_1.quantity +
                        order_item_2.course_price * order_item_2.quantity)
    expected_total = sum_of_snapshots.quantize(
        Decimal('0.01'), rounding=ROUND_HALF_UP)
    order.refresh_from_db()
    assert order.total_price == expected_total

    # cart cleared
    assert not CartItem.objects.filter(user=user).exists()

    # students quantity increased automatically
    course_1.refresh_from_db()
    course_2.refresh_from_db()
    assert course_1.students_qty == 2
    assert course_2.students_qty == 3

    # success message
    messages = [str(msg) for msg in response.context['messages']]
    assert any("Payment was successful!" in msg for msg in messages)


@pytest.mark.django_db
def test_payment_post_empty_cart_redirects_to_cart(web_auth_client):
    """POST with empty cart redirects to the cart with warning."""
    url = reverse('shop:payment_view')
    response = web_auth_client.post(url, follow=True)

    assert response.redirect_chain[0][1] == 302
    assert response.request['PATH_INFO'] == reverse('shop:view_cart')

    messages = [str(msg) for msg in response.context['messages']]
    assert any("Your cart is empty" in msg for msg in messages)


# ---------- success page ----------

@pytest.mark.django_db
def test_order_success_requires_login(web_client):
    """Anonymous user is redirected to login for success page."""
    url = reverse('shop:order_success')
    response = web_client.get(url)
    assert response.status_code == 302

    parsed = urlparse(response.url)
    assert parsed.path == resolve_url('users:login')
    queryset = parse_qs(parsed.query)
    assert queryset.get(REDIRECT_FIELD_NAME) == [url]


@pytest.mark.django_db
def test_order_success_ok_for_authenticated(web_auth_client):
    """Authenticated user can open success page."""
    url = reverse('shop:order_success')
    response = web_auth_client.get(url)
    assert response.status_code == 200
    assert 'shop/order_success.html' in {t.name for t in response.templates}


# ---------- order history ----------

@pytest.mark.django_db
def test_order_history_lists_only_current_user_orders_newest_first(web_auth_client, user, user_factory):
    """History shows only current user's orders in '-created_at' order."""
    other_user = user_factory()
    now = timezone.now()

    order_1 = Order.objects.create(user=user)
    order_2 = Order.objects.create(user=user)
    other_order = Order.objects.create(user=other_user)   # must not be shown

    Order.objects.filter(pk=order_1.pk).update(
        created_at=now - timedelta(seconds=2))
    Order.objects.filter(pk=order_2.pk).update(created_at=now)
    Order.objects.filter(pk=other_order.pk).update(
        created_at=now - timedelta(seconds=4))

    order_1.refresh_from_db()
    order_2.refresh_from_db()
    other_order.refresh_from_db()

    url = reverse('shop:order_history')
    response = web_auth_client.get(url)
    assert response.status_code == 200

    template_names = [t.name for t in response.templates]
    assert 'shop/order_history.html' in template_names

    orders = list(response.context['orders'])
    assert other_order not in orders
    assert len(orders) == 2
    assert [order.id for order in orders] == [order_2.id, order_1.id]


@pytest.mark.django_db
def test_order_history_requires_login(web_client):
    """Anonymous user is redirected to login for order history."""
    url = reverse('shop:order_history')
    response = web_client.get(url)
    assert response.status_code == 302

    parsed = urlparse(response.url)
    assert parsed.path == resolve_url('users:login')
    queryset = parse_qs(parsed.query)
    assert queryset.get(REDIRECT_FIELD_NAME) == [url]
