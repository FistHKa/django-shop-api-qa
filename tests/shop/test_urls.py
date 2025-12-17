"""
URL routing tests for the shop application.

Covers:
    - Reversing named URLs in the 'shop' namespace.
    - Resolving each URL to the expected view function.
    - Paths with args (course_id / review pk) resolve correctly.
"""

import pytest
from django.urls import reverse, resolve
from shop import views


@pytest.mark.parametrize(
    "url_name, view, args",
    [
        # courses / listing
        ('index', views.index, []),
        ('single_course', views.single_course, [1]),

        # cart
        ('view_cart', views.view_cart, []),
        ('add_to_cart', views.add_to_cart, [1]),
        ('remove_from_cart', views.remove_from_cart, [1]),
        ('increase_quantity_courses_in_cart',
         views.increase_quantity_courses_in_cart, [1]),
        ('decrease_quantity_courses_in_cart',
         views.decrease_quantity_courses_in_cart, [1]),
        ('checkout', views.checkout_view, []),
        ('order_success', views.order_success, []),

        # orders
        ('order_history', views.order_history, []),

        # reviews
        ('delete_review', views.delete_review, [1]),

        # payment (demo)
        ('payment_view', views.payment_view, []),
    ]
)
def test_shop_urls_resolve_correct_view(url_name, view, args):
    """Each named URL reverses and resolves to the expected view."""
    url = reverse(f'shop:{url_name}', args=args)
    resolved_view = resolve(url).func
    assert resolved_view == view
