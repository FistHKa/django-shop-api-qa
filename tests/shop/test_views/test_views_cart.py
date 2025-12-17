"""
Test module for cart-related views in the shop application.

Covers:
    - View cart: auth/anon, items list, totals
    - Add / Remove item flows and redirects
    - Increase / Decrease quantity with limits (max = 5)
    - User isolation (one user's cart does not include another's items)
    - 404 on non-existent course_id for quantity operations
    - Boundary increase (4 -> 5)
    - Cascade on Course delete: items disappear, page still renders
"""

import pytest
from decimal import Decimal, ROUND_HALF_UP
from django.urls import reverse
from shop.models import CartItem


# ---------- view_cart ----------

@pytest.mark.django_db
def test_view_cart_authenticated_shows_items_and_total(web_auth_client, user, courses):
    """Authenticated user sees only their items and correct total."""
    course_1 = courses[0]
    course_2 = courses[1]

    cart_item_1 = CartItem.objects.create(
        user=user, course=course_1, quantity=2)
    cart_item_2 = CartItem.objects.create(
        user=user, course=course_2, quantity=3)

    url = reverse('shop:view_cart')
    response = web_auth_client.get(url)
    assert response.status_code == 200

    assert 'cart_items' in response.context
    items = list(response.context['cart_items'])
    assert len(items) == 2

    assert items[0].course == course_1
    assert items[0].quantity == 2
    exp_1 = (course_1.price * cart_item_1.quantity).quantize(
        Decimal('0.01'), rounding=ROUND_HALF_UP)
    assert items[0].subtotal == exp_1

    assert items[1].course == course_2
    assert items[1].quantity == 3
    exp_2 = (course_2.price * cart_item_2.quantity).quantize(
        Decimal('0.01'), rounding=ROUND_HALF_UP)
    assert items[1].subtotal == exp_2

    assert 'total_price' in response.context
    total_price = response.context['total_price']
    exp_total = (exp_1 + exp_2).quantize(
        Decimal('0.01'), rounding=ROUND_HALF_UP)
    assert total_price == exp_total


@pytest.mark.django_db
def test_view_cart_not_authenticated_user(web_client):
    """Unauthenticated users are redirected to the login page."""
    url = reverse('shop:view_cart')
    response = web_client.get(url)
    assert response.status_code == 302
    assert response.url == f"{reverse('users:login')}?next={url}"


# ---------- user isolation ----------

@pytest.mark.django_db
def test_view_cart_shows_only_current_users_items(web_auth_client, user, user_factory, courses):
    """
    Items of other users must not appear in current user's 
    cart and not affect total.
    """
    other_user = user_factory()
    course_1, course_2, course_3 = courses[0], courses[1], courses[2]

    cart_item_1 = CartItem.objects.create(
        user=user, course=course_1, quantity=2)
    cart_item_2 = CartItem.objects.create(
        user=user, course=course_2, quantity=1)
    CartItem.objects.create(
        user=other_user, course=course_3, quantity=3)   # must be hidden

    url = reverse('shop:view_cart')
    response = web_auth_client.get(url)
    assert response.status_code == 200

    assert 'cart_items' in response.context
    items = list(response.context['cart_items'])
    assert {cart_item.course_id for cart_item in items} == {
        course_1.id, course_2.id}

    exp_total = (cart_item_1.subtotal +
                 cart_item_2.subtotal).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    assert response.context['total_price'] == exp_total


# ---------- add / remove ----------

@pytest.mark.django_db
def test_add_to_cart(web_auth_client, user, courses):
    """Authenticated users can add multiple courses; redirects back to referer."""
    referer = reverse('shop:index')

    url_1 = reverse('shop:add_to_cart', args=[courses[0].id])
    response_1 = web_auth_client.post(url_1, HTTP_REFERER=referer)

    url_2 = reverse('shop:add_to_cart', args=[courses[1].id])
    response_2 = web_auth_client.post(url_2, HTTP_REFERER=referer)

    assert response_1.status_code == 302
    assert response_1.url.endswith(referer)
    assert response_2.status_code == 302
    assert response_2.url.endswith(referer)

    cart_items_1 = CartItem.objects.get(user=user, course=courses[0])
    cart_items_2 = CartItem.objects.get(user=user, course=courses[1])

    assert cart_items_1.course == courses[0]
    assert cart_items_1.quantity == 1

    assert cart_items_2.course == courses[1]
    assert cart_items_2.quantity == 1


@pytest.mark.django_db
def test_add_to_cart_without_referer_falls_back_to_index(web_auth_client, courses):
    """If Referer does not exist — redirect to index (fallback)."""
    url = reverse('shop:add_to_cart', args=[courses[0].id])
    response = web_auth_client.post(url)
    assert response.status_code == 302
    assert response.url == reverse('shop:index')


@pytest.mark.django_db
def test_remove_from_cart(web_auth_client, user, courses):
    """Removing an item deletes it and redirects to cart page."""
    referer = reverse('shop:view_cart')
    CartItem.objects.create(user=user, course=courses[0], quantity=2)

    assert CartItem.objects.count() == 1

    url = reverse('shop:remove_from_cart', args=[courses[0].id])
    response = web_auth_client.post(url, HTTP_REFERER=referer)

    assert response.status_code == 302
    assert response.url.endswith(referer)

    assert not CartItem.objects.filter(user=user, course=courses[0]).exists()
    assert CartItem.objects.count() == 0


# ---------- quantity: increase / decrease ----------

@pytest.mark.django_db
def test_increase_quantity_courses_in_cart(web_auth_client, user, courses):
    """Increasing quantity works and does not exceed the max (5)."""
    referer = reverse('shop:view_cart')
    course_1 = courses[0]
    course_2 = courses[2]

    cart_item_1 = CartItem.objects.create(
        user=user, course=course_1, quantity=1)
    cart_item_2 = CartItem.objects.create(
        user=user, course=course_2, quantity=5)

    url = reverse('shop:increase_quantity_courses_in_cart', args=[course_1.id])
    response_1 = web_auth_client.post(url, HTTP_REFERER=referer)

    assert response_1.status_code == 302
    assert response_1.url.endswith(referer)

    cart_item_1.refresh_from_db()
    assert cart_item_1.course == course_1
    assert cart_item_1.quantity == 2
    assert cart_item_2.quantity == 5

    url = reverse('shop:increase_quantity_courses_in_cart', args=[course_2.id])
    response_2 = web_auth_client.post(url, HTTP_REFERER=referer)

    assert response_2.status_code == 302
    assert response_2.url.endswith(referer)

    cart_item_2.refresh_from_db()
    assert cart_item_2.course == course_2
    assert cart_item_2.quantity == 5


@pytest.mark.django_db
def test_decrease_quantity_courses_in_cart(web_auth_client, user, courses):
    """Decreasing quantity works; reaching 0 removes the item."""
    referer = reverse('shop:view_cart')
    course = courses[0]
    cart_item = CartItem.objects.create(user=user, course=course, quantity=2)

    url = reverse('shop:decrease_quantity_courses_in_cart', args=[course.id])
    response_1 = web_auth_client.post(url, HTTP_REFERER=referer)

    assert response_1.status_code == 302
    assert response_1.url.endswith(referer)

    cart_item.refresh_from_db()
    assert CartItem.objects.count() == 1
    assert cart_item.quantity == 1

    response_2 = web_auth_client.post(url, HTTP_REFERER=referer)

    assert response_2.status_code == 302
    assert response_2.url.endswith(referer)

    assert CartItem.objects.count() == 0
    assert not CartItem.objects.filter(user=user, course=course).exists()


# ---------- 404 for non-existent course_id (increase/decrease) ----------

@pytest.mark.django_db
def test_increase_quantity_non_existent_course_returns_404(web_auth_client):
    """Non-existent course_id -> 404 for increase endpoint."""
    url = reverse('shop:increase_quantity_courses_in_cart', args=[999999])
    response = web_auth_client.post(url)
    assert response.status_code == 404


@pytest.mark.django_db
def test_decrease_quantity_non_existent_course_returns_404(web_auth_client):
    """Non-existent course_id -> 404 for decrease endpoint."""
    url = reverse('shop:decrease_quantity_courses_in_cart', args=[999999])
    response = web_auth_client.post(url)
    assert response.status_code == 404


# ---------- boundary case: 4 -> 5 ----------

@pytest.mark.django_db
def test_increase_boundary_reaches_exact_max(web_auth_client, user, courses):
    """Boundary check: quantity=4 increased becomes exactly 5 (the max)."""
    referer = reverse('shop:view_cart')
    course = courses[0]
    cart_item = CartItem.objects.create(user=user, course=course, quantity=4)

    url = reverse('shop:increase_quantity_courses_in_cart', args=[course.id])
    response = web_auth_client.post(url, HTTP_REFERER=referer)

    assert response.status_code == 302
    assert response.url.endswith(referer)

    cart_item.refresh_from_db()
    assert cart_item.quantity == 5


# ---------- cascade on Course delete ----------

@pytest.mark.django_db
def test_course_delete_removes_cart_items_and_view_cart_still_renders(web_auth_client, user, courses):
    """Deleting a Course cascades to CartItem; cart page still renders with total 0.00."""
    course = courses[0]
    CartItem.objects.create(user=user, course=course, quantity=3)
    assert CartItem.objects.count() == 1

    course.delete()
    assert CartItem.objects.count() == 0

    url = reverse('shop:view_cart')
    response = web_auth_client.get(url)
    assert response.status_code == 200
    assert list(response.context['cart_items']) == []
    assert response.context['total_price'] == Decimal('0.00')
