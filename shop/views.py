"""
Views for the shop application.

This module contains function-based views for the main e-commerce flow:
    - Catalog browsing (index, single course).
    - Cart management (add/remove/increase/decrease items, view cart).
    - Order processing (checkout, payment, success, order history).
    - Review management (create/delete reviews).

All views are decorated with proper access control (`@login_required`,
`@require_POST`) and provide feedback through Django messages. 
Database operations that must be consistent (e.g., creating orders
and order items) are wrapped in `transaction.atomic()` for atomicity.
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from .models import Course, CartItem, Order, OrderItem, Category, Review
from .forms import ReviewForm
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.urls import reverse
from django.db.models import Avg, Count
from django.db.models import F
from django.db import transaction
from decimal import Decimal, ROUND_HALF_UP

# Сonstants
MAX_CART_ITEMS_QTY = 5  # keep in sync with the DB constraint


# Index
def index(request):
    """
    Display a list of courses with search, category filtering, sorting
    and pagination.

    Query parameters:
        search (str, optional): Filter courses by title (case-insensitive).
        category (int, optional): Filter courses by category ID.
        sort (str, optional): Sorting option:
            - 'low_price'  -> ascending by price
            - 'high_price' -> descending by price
            - 'students'   -> descending by number of students
            - default      -> newest first (by ID)
        page (int, optional): Page number for pagination (5 courses per page).

    Returns:
        HttpResponse: Rendered 'shop/courses.html' with paginated courses and applied filters.
    """
    courses = Course.objects.select_related('category').all()
    categories = Category.objects.all()

    # Search
    search_query = request.GET.get('search')
    if search_query:
        courses = courses.filter(title__icontains=search_query)

    # Filter by category
    category_id = request.GET.get('category')
    if category_id and category_id.isdigit():
        courses = courses.filter(category__id=int(category_id))

    # Sorting
    sort_option = request.GET.get('sort')
    valid_sort = {'low_price', 'high_price', 'students'}

    if sort_option == 'low_price':
        courses = courses.order_by('price')
    elif sort_option == 'high_price':
        courses = courses.order_by('-price')
    elif sort_option == 'students':
        courses = courses.order_by('-students_qty')
    else:
        courses = courses.order_by('-id')

    sort_for_context = sort_option if sort_option in valid_sort else ""

    # Pagination (5 per page)
    paginator = Paginator(courses, 5)
    page_obj = paginator.get_page(request.GET.get('page'))

    # Preserve all current GET params except "page"
    qs = request.GET.copy()
    qs.pop('page', None)
    base_qs = qs.urlencode()

    context = {
        'courses': courses,
        'categories': categories,
        'page_obj': page_obj,
        'selected_category': category_id,
        'search_query': search_query or "",
        'sort_option': sort_for_context,
        'base_qs': base_qs,
    }
    return render(request, 'shop/courses.html', context)


# Single_course
def single_course(request, course_id):
    """
    Display a single course page with details and user reviews.
    Authenticated users can post a new review.

    Path parameters:
        course_id (int): ID of the course to display.

    POST behavior (adding a review):
        - Requires an authenticated user.
        - If not logged in -> redirect to login page with ?next=<current_path>.
        - If logged in and form is valid -> save review and redirect back
          to the course page (PRG pattern).

    Context:
        course (Course): Selected course (category is fetched via select_related).
        form (ReviewForm): Bound or unbound review form.
        reviews (QuerySet[Review]): Most recent first, with user pre-fetched.
        reviews_count (int): Total number of reviews for the course.
        avg_rating (float|None): Average rating across all course reviews.

    Returns:
        HttpResponse: Rendered 'shop/single_course.html'.
    """
    # Get course + its category
    course = get_object_or_404(
        Course.objects.select_related('category'), pk=course_id)

    # Initialize review form
    form = ReviewForm(
        request.POST or None,
        user=(request.user if request.user.is_authenticated else None),
        course=course,
    )

    if request.method == 'POST':
        if not request.user.is_authenticated:
            messages.error(request, "You must be logged in to leave a review")
            login_url = f"{reverse('users:login')}?next={request.path}"
            return redirect(login_url)

        if form.is_valid():
            review = form.save(commit=False)
            review.course = course
            review.user = request.user
            review.save()
            messages.success(request, "Thanks for your review!")
            # PRG pattern: redirect after POST to avoid resubmission
            return redirect('shop:single_course', course_id=course.id)

    # Reviews (latest first) + fetch user data
    reviews = course.review.select_related(
        'user').all().order_by('-created_at')

    # Aggregate stats (count + average rating)
    stats = reviews.aggregate(
        reviews_count=Count('pk'),
        avg_rating=Avg('rating')
    )

    return render(request, 'shop/single_course.html', {
        'course': course,
        'form': form,
        'reviews': reviews,
        'reviews_count': stats['reviews_count'],
        'avg_rating': stats['avg_rating'],
    })


# Cart
@login_required
@require_POST
def add_to_cart(request, course_id):
    """
    Add a course to the user's shopping cart.

    Behavior:
        - If it does not exist, create the item with quantity = 1.
        - If the item exists and quantity < MAX_CART_ITEMS_QTY, increment by 1.
        - If the item exists and quantity > MAX_CART_ITEMS_QTY, no increment is made.
        - Displays a Django message indicating the action (added, increased, or maximum reached).

    Args:
        request (HttpRequest): The current HTTP request. 
                               Must be POST and from an authenticated user.
        course_id (int): Primary key of the course to add.

    Returns:
        HttpResponseRedirect: Redirects back to the referring page 
                              (or to 'shop:index' as a fallback).
    """
    course = get_object_or_404(Course, pk=course_id)
    cart_item, created = CartItem.objects.get_or_create(
        user=request.user, course=course,  defaults={'quantity': 1})

    if created:
        messages.success(request, "Course added to cart")
    else:
        if cart_item.quantity < MAX_CART_ITEMS_QTY:
            cart_item.quantity = F('quantity') + 1
            cart_item.save(update_fields=['quantity'])
            cart_item.refresh_from_db(fields=['quantity'])
            messages.success(request, "Quantity increased")
        else:
            messages.info(request, f"Maximum quantity is {MAX_CART_ITEMS_QTY}")

    return redirect(request.META.get('HTTP_REFERER', reverse('shop:index')))


@login_required
@require_POST
def remove_from_cart(request, course_id):
    """
    Remove course from the user's shopping cart.

    Behavior:
        - Deletes the CartItem entry for the given user and course, if exists.
        - If the CartItem does not exist, nothing happens.

    Args:
        request (HttpRequest): The current HTTP request. Must be from an authenticated user.
        course_id (int): Primary key of the course to remove.

    Returns:
        HttpResponseRedirect: Redirects to the cart view ('shop:view_cart').    
    """
    CartItem.objects.filter(user=request.user, course_id=course_id).delete()
    messages.success(request, "Item removed from cart")
    return redirect('shop:view_cart')


@login_required
def view_cart(request):
    """
    Display the contents of the user's shopping cart.

    Args:
        request (HttpRequest): The current HTTP request. Must be from an authenticated user.

    Context:
        cart_items (QuerySet[CartItem]): All cart items for the current user.
        total_price (Decimal): Sum of all item subtotals, rounded to 2 decimals.

    Returns:
        HttpResponse: Rendered cart page ('shop/cart.html') with items and total price.
    """
    cart_items = CartItem.objects.select_related(
        'course').filter(user=request.user)
    total_price = sum((item.subtotal for item in cart_items), Decimal('0.00'))
    total_price = total_price.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    return render(request, 'shop/cart.html', {
        'cart_items': cart_items,
        'total_price': total_price,
        'MAX_CART_ITEMS_QTY': MAX_CART_ITEMS_QTY,
    })


@login_required
@require_POST
def increase_quantity_courses_in_cart(request, course_id):
    """
    Increase quantity for a cart item up to MAX_CART_ITEMS_QTY.

    Behavior:
        - If the cart item exists and its quantity is less than MAX_CART_ITEMS_QTY,
          increment quantity by 1.
        - If the cart item already has quantity = MAX_CART_ITEMS_QTY,
          no increment is made and no message is shown
          (the template disables the "+" button in this case).
        - Displays a Django message to inform the user about the action.

    Args:
        request (HttpRequest): The current HTTP request. Must be POST and
                               from an authenticated user.
        course_id (int): Primary key of the course to increase in the user's cart.

    Returns:
        HttpResponseRedirect: Redirects back to the referring page
                              (or to 'shop:view_cart' if no referer).
    """
    item = get_object_or_404(CartItem.objects.select_related(
        'course'), user=request.user, course_id=course_id)

    if item.quantity < MAX_CART_ITEMS_QTY:
        item.quantity = F('quantity') + 1
        item.save(update_fields=['quantity'])
        item.refresh_from_db(fields=['quantity'])
        messages.success(request, "Quantity increased")

    return redirect(request.META.get('HTTP_REFERER', reverse('shop:view_cart')))


@login_required
@require_POST
def decrease_quantity_courses_in_cart(request, course_id):
    """
    Decrease quantity for a cart item; if it would drop below 1, delete the item.

    Behavior:
        - If the cart item exists and its quantity is greater than 1, 
          decrement quantity by 1.
        - If the cart item exists and quantity equals 1, delete the item from the cart.
        - Displays a Django message to inform the user about the action.

    Args:
        request (HttpRequest): The current HTTP request. Must be POST and
                               from an authenticated user.
        course_id (int): Primary key of the course to decrease in the user's cart.

    Returns:
        HttpResponseRedirect: Redirects back to the referring page
                              (or to 'shop:view_cart' if no referer).
    """
    item = get_object_or_404(CartItem.objects.select_related(
        'course'), user=request.user, course_id=course_id)

    if item.quantity > 1:
        item.quantity = F('quantity') - 1
        item.save(update_fields=['quantity'])
        item.refresh_from_db(fields=['quantity'])
        messages.success(request, "Quantity decreased")
    else:
        item.delete()
        messages.success(request, "Item removed from cart")

    return redirect(request.META.get('HTTP_REFERER', reverse('shop:view_cart')))


# Order
@login_required
def checkout_view(request):
    """
    Display checkout page with current cart items and total price.

    Behavior:
        - If the cart is empty, redirect to the cart page with warning.
        - Otherwise renders 'shop/checkout.html' with items and price.

    Args:
        request (HttpeRequest): The current HTTP request. Must be from 
                                an authenticated user.

    Context:
        cart_items (QuerySet[CartItem]): User's cart items with course pre-fetched.
        total_price (Decimal): Sum of item subtotals, quantized to 2 decimals.

    Returns:
        HttpResponse: Rendered checkout page ('shop/checkout.html') 
                      with items and total price.
    """
    cart_items = CartItem.objects.select_related(
        'course').filter(user=request.user)

    if not cart_items.exists():
        messages.warning(request, "Your cart is empty")
        return redirect('shop:view_cart')

    total_price = sum((item.subtotal for item in cart_items), Decimal('0.00'))
    total_price = total_price.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    return render(request, 'shop/checkout.html', {
        'cart_items': cart_items,
        'total_price': total_price
    })


@login_required
def payment_view(request):
    """
    Handle payment flow: confirmation (GET) and order creation (POST).

    Behavior:
        GET:
            - If the cart is empty, redirect to the cart page with warning.
            - Otherwise, render 'shop/payment.html' with 
              cart_items and total_price.
        POST:
            - If the cart is empty, redirect to the cart page with warning.
            - Otherwise:
                * Create a new Order for the current user.
                * Bulk insert OrderItems with snapshot fields
                  (course_title, course_price, quantity).
                * Calculate and store the order total in Order.total_price.
                * Atomically increase Course.students_qty using F().
                * Clear the user's cart.
                * Redirect to 'shop:order_success' with success message.

    Args:
        request (HttpRequest): The current HTTP request. Must be from
                               an authenticated user.

    Context (for GET requests):
        cart_items (QuerySet[CartItem]): User's cart items with course pre-fetched.
        total_price (Decimal): Sum of item subtotals, quantized to 2 decimals.

    Returns:
        HttpResponse: 
            - GET → Rendered 'shop/payment.html' with cart items and total.
            - POST → Redirect to 'shop:order_success' after creating order.
    """
    cart_items = CartItem.objects.select_related(
        'course').filter(user=request.user)

    if request.method == 'GET':
        if not cart_items.exists():
            messages.warning(request, "Your cart is empty")
            return redirect('shop:view_cart')

        total_price = sum((ci.subtotal for ci in cart_items), Decimal('0.00'))
        total_price = total_price.quantize(
            Decimal('0.01'), rounding=ROUND_HALF_UP)

        return render(request, 'shop/payment.html', {
            'cart_items': cart_items,
            'total_price': total_price,
        })

    # POST - 'payment'
    if request.method == 'POST':
        if not cart_items.exists():
            messages.warning(request, "Your cart is empty")
            return redirect('shop:view_cart')

        # 'All' or 'nothing'
        with transaction.atomic():
            # 1) Create the order
            order = Order.objects.create(user=request.user)

            # 2) Create order lines with snapshot fields
            to_create = [
                OrderItem(
                    order=order,
                    course=ci.course,
                    course_title=ci.course.title,
                    course_price=ci.course.price,
                    quantity=ci.quantity,
                )
                for ci in cart_items
            ]
            OrderItem.objects.bulk_create(to_create)

            # 3) Calculate and store total
            order_total = sum(
                (oi.course_price * oi.quantity for oi in to_create), Decimal('0.00'))
            order_total = order_total.quantize(
                Decimal('0.01'), rounding=ROUND_HALF_UP)
            order.total_price = order_total
            order.save(update_fields=['total_price'])

            # 4) Increase enrolled students
            for ci in cart_items:
                ci.course.students_qty = F('students_qty') + ci.quantity
                ci.course.save(update_fields=['students_qty'])

            # 5) Clear cart
            cart_items.delete()

        messages.success(request, "Payment was successful!")
        return redirect('shop:order_success')


@login_required
def order_success(request):
    """Display order success page."""
    return render(request, 'shop/order_success.html')


@login_required
def order_history(request):
    """
    Display a list of user's past orders.

    Behavior:
        - Fetch all orders for the current user, 
          sorted by creation date (newest first).
        - Renders 'shop/order_history.html' with the list of orders.

    Args:
        request (HttpRequest): The current HTTP request. Must be from
                               an authenticated user.

    Context:
        orders (QuerySet[Order]): All orders of the current user, 
                                  ordered by '-created_at'.

    Returns:
        HttpResponse: Rendered order history page ('shop/order_history.html')
                      with the user's past orders.
    """
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'shop/order_history.html', {'orders': orders})


# Review
@login_required
@require_POST
def delete_review(request, pk):
    """
    Delete a review by its primary key.

    Behavior:
        - Fetch the review (404 if not found).
        - If the current user is the author of the review or is staff,
          delete the review with success message.
        - Otherwise, do not delete the review and show an error message.
        - Redirect back to the related course page.

    Args:
        request (HttpRequest): The current HTTP request. Must be POST and
                               from an authenticated user.
        pk (int): Primary key of the review to delete.

    Returns:
        HttpResponseRedirect: Redirects to 'shop:single_course' for the
                              review's course (always redirects, regardless of outcome).
    """
    review = get_object_or_404(Review.objects.select_related('course'), pk=pk)
    course_id = review.course_id

    if request.user == review.user or request.user.is_staff:
        review.delete()
        messages.success(request, "Review deleted successfully")
    else:
        messages.error(request, "You can only delete your own reviews")

    return redirect('shop:single_course', course_id=course_id)
