"""
URL configuration for the shop application.

Routes:
- Index / Courses: list view and single course details.
- Cart: cart operations (add, remove, update quantity, checkout).
- Orders: order history.
- Reviews: review operations (delete).
- Payment: payment endpoint (demo).
"""

from django.urls import path
from . import views

app_name = 'shop'

urlpatterns = [
    # All Courses
    path('', views.index, name='index'),

    # Single Course
    path('courses/<int:course_id>/', views.single_course, name='single_course'),

    # Cart
    path('cart/', views.view_cart, name='view_cart'),
    path('cart/add/<int:course_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/remove/<int:course_id>/',
         views.remove_from_cart, name='remove_from_cart'),
    path('cart/increase/<int:course_id>/',
         views.increase_quantity_courses_in_cart, name='increase_quantity_courses_in_cart'),
    path('cart/decrease/<int:course_id>/',
         views.decrease_quantity_courses_in_cart, name='decrease_quantity_courses_in_cart'),
    path('cart/checkout/',
         views.checkout_view, name='checkout'),
    path('cart/success/',
         views.order_success, name='order_success'),

    # Orders
    path('orders/', views.order_history, name='order_history'),

    # Reviews
    path('reviews/<int:pk>/delete/', views.delete_review, name='delete_review'),

    # Payments (demo)
    path('payment/fake/', views.payment_view, name='payment_view'),
]
