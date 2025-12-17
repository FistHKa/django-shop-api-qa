"""
Models for the shop application.

Includes:
- Category: course category.
- Course: sellable course with title, price, students_qty,
  reviews_qty and category.
- CartItem: user's cart line (course + quantity).
- Order / OrderItem: immutable snapshot of purchased items.
- Review: user feedback with 1-5 rating.
"""

from django.db import models
from django.contrib.auth.models import User
from decimal import Decimal, ROUND_HALF_UP
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db.models import CheckConstraint, Q, UniqueConstraint


class Category(models.Model):
    """A course category used to group courses."""

    title = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self) -> str:
        return self.title


class Course(models.Model):
    """ 
    A sellable course with title, price, students_qty,
    reviews_qty and category.

    `students_qty` is a server-maintained counter:
    it is incremented in the checkout flow after a successful purchase.
    """

    title = models.CharField(max_length=255)
    price = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
    )

    students_qty = models.PositiveIntegerField(default=0)
    reviews_qty = models.PositiveIntegerField(default=0)

    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name='courses')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ('-created_at',)
        # quickly sort/filter
        indexes = [
            models.Index(fields=['category', 'created_at']),
            models.Index(fields=['price']),
        ]

    def __str__(self) -> str:
        return self.title


class CartItem(models.Model):
    """A single line in the user's shopping cart."""

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(
        default=1, validators=[MinValueValidator(1), MaxValueValidator(5)])

    class Meta:
        constraints = [
            UniqueConstraint(
                fields=('user', 'course'),
                name='unique_cartitem_user_course'
            ),
            CheckConstraint(
                check=Q(quantity__gte=1) & Q(quantity__lte=5),
                name='cartitem_quantity_between_1_and_5',
            ),
        ]
        ordering = ('user_id', 'course_id')

    @property
    def subtotal(self) -> Decimal:
        """Return course price * quantity as Decimal rounded to 2 decimals."""

        amount = (self.course.price * self.quantity)
        # Round half up to two decimals
        return amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    def __str__(self) -> str:
        return f"{self.user.username} - {self.course.title} ({self.quantity})"


class Order(models.Model):
    """A placed order grouping immutable order items."""

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    # Snapshot total_price at the time of payment
    total_price = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal('0.00'))

    class Meta:
        ordering = ('-created_at',)

    def get_total_price(self) -> Decimal:
        """Return cached total (already a snapshot)."""
        return self.total_price

    def __str__(self) -> str:
        return f"Order #{self.id} by {self.user.username}"


class OrderItem(models.Model):
    """
    An immutable snapshot of a course within an order.

    `course_title` and `course_price` are copied at creation time so that
    later catalog changes do not affect historical orders.
    """

    order = models.ForeignKey(
        Order, related_name='items', on_delete=models.CASCADE)
    course = models.ForeignKey(
        Course, on_delete=models.SET_NULL, null=True, blank=True)

    # Snapshot fields
    course_title = models.CharField(
        'Course', max_length=255, default='(deleted)')
    course_price = models.DecimalField('Price', max_digits=8, decimal_places=2, default=Decimal(
        '0.00'), validators=[MinValueValidator(Decimal('0.00'))])

    quantity = models.PositiveIntegerField(
        default=1, validators=[MinValueValidator(1)])

    class Meta:
        ordering = ('-id',)

    def __str__(self) -> str:
        return f"{self.course_title} x {self.quantity}"


class Review(models.Model):
    """
    A user review for a course with a 1-5 rating.
    Users can post at most one review per course.
    """
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]

    user = models.ForeignKey(User, on_delete=models.CASCADE, db_index=True)
    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name='review')
    text = models.TextField()
    rating = models.IntegerField(
        choices=RATING_CHOICES,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ('-created_at',)
        constraints = [
            UniqueConstraint(
                fields=('user', 'course'),
                name='unique_review_per_user_per_course',
            ),
            CheckConstraint(
                check=Q(rating__gte=1) & Q(rating__lte=5),
                name="rating_between_1_and_5",
            ),
        ]

    def __str__(self) -> str:
        return f"Review by {self.user.username}. Rating - {self.rating}"
