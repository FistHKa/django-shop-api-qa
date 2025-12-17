"""
Admin configuration for shop application.

This module:
- Brands the Django admin (site header/title/index title).
- Registers admin for: Course, Category, CartItem, Order, OrderItem, Review.
- Adds inlines:
    * CoursesInline on Category - quick list of courses in the category.
    * OrderItemInline on Order - quick list of order items (read-only fields).
- Optimizes changelists with select_related, search, list filters, date hierarchy,
  pagination, ordering and autocomplete widgets.
- Displays business-specific data:
    * CategoryAdmin shows a sortable `courses_count` (via QuerySet annotation).
    * OrderItemAdmin displays immutable order fields (`course_title`, `course_price`)
      and compares them with the current Course price (`current_course_price`, `price_changed`).
"""

from django.contrib import admin
from django.db.models import Count
from .models import Category, Course, CartItem, Order, OrderItem, Review

# Branding
admin.site.site_header = "Courses Admin"
admin.site.site_title = "My courses"
admin.site.index_title = "Welcome to the Courses admin area"


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    """Admin list for courses with quick search and filters."""
    list_display = ('title', 'price', 'category',
                    'students_qty', 'reviews_qty', 'created_at')
    readonly_fields = ('students_qty',)
    list_filter = ('category',)
    search_fields = ('title', 'category__title')
    ordering = ('-created_at',)
    date_hierarchy = 'created_at'
    list_per_page = 20
    list_select_related = ('category',)
    autocomplete_fields = ('category',)


class CoursesInline(admin.TabularInline):
    """Inline to show courses inside a Category page."""
    model = Course
    fields = ('title', 'price', 'created_at')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)
    extra = 0
    show_change_link = True


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Admin for categories with inline courses and counters."""
    list_display = ('id', 'title', 'created_at', 'courses_count')
    search_fields = ('title', 'id')
    date_hierarchy = 'created_at'
    readonly_fields = ('created_at',)
    inlines = [CoursesInline]

    def get_queryset(self, request):
        # annotate number of courses to avoid per-row count queries
        qs = super().get_queryset(request)
        return qs.annotate(_courses_count=Count('courses'))

    @admin.display(description='Courses', ordering='_courses_count')
    def courses_count(self, obj):
        return getattr(obj, '_courses_count', 0)


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    """Admin for cart items."""
    list_display = ('user', 'course', 'quantity')
    list_filter = ('user',)
    search_fields = ('user__username', 'course__title')
    list_select_related = ('user', 'course')
    autocomplete_fields = ('user', 'course')


class OrderItemInline(admin.TabularInline):
    """Inline admin for order items inside the Order page."""
    model = OrderItem
    fields = ('course_title', 'course_price', 'quantity')
    readonly_fields = ('course_title', 'course_price', 'quantity')
    extra = 0
    show_change_link = True


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    """Admin for orders."""
    list_display = ('id', 'user', 'created_at')
    list_filter = ('user', 'created_at')
    search_fields = ('id', 'user__username')
    date_hierarchy = 'created_at'
    list_select_related = ('user',)
    ordering = ('-created_at',)
    autocomplete_fields = ('user',)
    inlines = [OrderItemInline]


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    """Admin for order items, with helpful related fields."""
    list_display = ('id', 'order', 'course_title', 'course_price',
                    'current_course_price', 'price_changed', 'quantity')
    list_filter = ('order', 'course')
    list_select_related = ('order', 'course')
    readonly_fields = ('course_title', 'course_price')
    search_fields = ('order__id', 'course_title', 'course__title')
    empty_value_display = '—'

    @admin.display(description="Current price", ordering='course__price')
    def current_course_price(self, obj):
        return obj.course.price if obj.course_id else None

    @admin.display(boolean=True, description="Price changed?")
    def price_changed(self, obj):
        return bool(obj.course_id and obj.course.price != obj.course_price)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """Admin for reviews."""
    list_display = ('user', 'course', 'text', 'rating', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('user__username', 'course__title')
    list_select_related = ('user', 'course')
    ordering = ('-created_at',)
