"""
Tests for Django admin configuration in the shop app.

Covers:
    - Registration of all models in the admin site.
    - CourseAdmin: key columns and options (search, filters, ordering, etc.).
    - CategoryAdmin: queryset annotation + `courses_count` display.
    - OrderAdmin: has OrderItem inline.
    - OrderItemAdmin: readonly snapshot fields + computed columns work.
    - ReviewAdmin: basic columns, search, and ordering.
    - Smoke: Orders changelist renders for a superuser.
"""

import pytest
from django.contrib.admin.sites import AdminSite, site as admin_site
from django.urls import reverse
from shop.admin import (
    CourseAdmin, CategoryAdmin, OrderAdmin, OrderItemAdmin, ReviewAdmin
)
from shop.models import Course, Category, Order, OrderItem, Review


# ---------- registration ----------

def test_admin_registers_all_models():
    """All models are registered with the admin site."""
    for model in (Course, Category, Order, OrderItem, Review):
        assert admin_site.is_registered(model)


# ---------- CourseAdmin ----------

def test_course_admin_config():
    """CourseAdmin exposes expected columns and options."""
    admin = CourseAdmin(Course, AdminSite())
    # displayed columns
    assert {'title', 'price', 'category', 'students_qty', 'reviews_qty', 'created_at'}.issubset(
        set(admin.list_display)
    )
    # options in admin.py
    assert admin.list_filter == ('category',)
    assert admin.search_fields == ('title', 'category__title')
    assert admin.ordering == ('-created_at',)
    assert admin.list_select_related == ('category',)
    assert admin.autocomplete_fields == ('category',)
    assert admin.date_hierarchy == 'created_at'
    assert admin.list_per_page == 20


# ---------- CategoryAdmin (annotation + columns) ----------

@pytest.mark.django_db
def test_category_admin_queryset_and_display_count(category_factory, course_factory):
    """CategoryAdmin annotates courses count and shows it via courses_count()."""
    category = category_factory()
    course_factory(category=category)
    course_factory(category=category)

    admin = CategoryAdmin(Category, AdminSite())
    qs = admin.get_queryset(None)
    row = qs.get(pk=category.pk)

    assert admin.courses_count(row) == 2


# ---------- OrderAdmin (inline) ----------

def test_order_admin_has_orderitem_inline():
    """OrderAdmin includes OrderItem inline on the order page."""
    admin = OrderAdmin(Order, AdminSite())
    inline_models = {inline.model for inline in admin.inlines}
    assert OrderItem in inline_models


# ---------- OrderItemAdmin (readonly + computed) ----------

@pytest.mark.django_db
def test_orderitem_admin_readonly_and_computed_fields(course_factory, user_factory):
    """
    OrderItemAdmin keeps snapshot fields readonly and computed helpers behave:
    - current_course_price returns live Course.price
    - price_changed reflects mismatch between snapshot and current price
    """
    admin = OrderItemAdmin(OrderItem, AdminSite())

    assert {'course_title', 'course_price'}.issubset(
        set(admin.readonly_fields))

    course = course_factory(price='10.00', title='course')
    order = Order.objects.create(user=user_factory())
    order_item = OrderItem.objects.create(
        order=order, course=course,
        course_title=course.title,
        course_price=course.price,
        quantity=1
    )

    assert admin.current_course_price(order_item) == course.price
    assert admin.price_changed(order_item) is False

    course.price = '12.00'
    course.save(update_fields=['price'])
    assert admin.price_changed(order_item) is True


# ---------- ReviewAdmin ----------

def test_review_admin_basics():
    """ReviewAdmin exposes expected columns, search, select_related and ordering."""
    admin = ReviewAdmin(Review, AdminSite())
    assert {'user', 'course', 'text', 'rating',
            'created_at'}.issubset(set(admin.list_display))
    assert admin.search_fields == ('user__username', 'course__title')
    assert admin.list_select_related == ('user', 'course')
    assert admin.ordering == ('-created_at',)


# ---------- Changelist smoke ----------

@pytest.mark.django_db
def test_orders_changelist_renders_for_superuser(web_admin_client, user_factory):
    """Orders changelist page renders (200) and shows basic content."""
    user_1 = user_factory()
    user_2 = user_factory()
    Order.objects.create(user=user_1)
    Order.objects.create(user=user_2)

    url = reverse('admin:shop_order_changelist')
    response = web_admin_client.get(url)

    assert response.status_code == 200
    html = response.content.decode(response.charset)
    assert 'Order' in html or 'Orders' in html
    assert (user_1.username in html) or (user_2.username in html)
