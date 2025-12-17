"""
Tests for the Review model.

Covers:
    - __str__ and created_at
    - FK relations (user, course) + reverse related_name="review"
    - Validation: rating must be in 1..5 (choices + Min/Max validators)
    - Uniqueness: one review per (user, course)
    - Deletions: CASCADE on user and course
    - Ordering: newest first ('-created_at')
"""

import pytest
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from shop.models import Review
from datetime import timedelta
from django.utils import timezone


# ---------- basics ----------

@pytest.mark.django_db
def test_review_str_and_created_at(user, course_factory):
    """__str__ uses username + rating; created_at is auto-populated."""
    course = course_factory(title="Pytest Course", price=Decimal('49.99'))
    review = Review.objects.create(
        user=user,
        course=course,
        text="Great course",
        rating=4
    )

    assert str(review) == f"Review by {user.username}. Rating - 4"
    assert review.created_at is not None


@pytest.mark.django_db
def test_review_reverse_related_name_on_course(user, course_factory):
    """Course.review manager returns the course's reviews."""
    course = course_factory()
    review = Review.objects.create(
        user=user,
        course=course,
        text='Nice',
        rating=5
    )

    qs = course.review.all()
    assert list(qs) == [review]


# ---------- validation (rating in 1..5) ----------

@pytest.mark.django_db
@pytest.mark.parametrize('good', [1, 3, 5])
def test_review_valid_rating_choices(user, course_factory, good):
    """Ratings within 1..5 are accepted by model validators."""
    course = course_factory()
    review = Review(
        user=user, course=course, text="Great course", rating=good)
    review.full_clean()
    review.save()

    assert review.text == "Great course"
    assert review.rating in dict(Review.RATING_CHOICES)
    assert review.rating == good


@pytest.mark.django_db
@pytest.mark.parametrize('bad', [-1, 0, 6])
def test_review_invalid_rating_choices(user, course_factory, bad):
    """Ratings outside 1..5 are rejected by model validators."""
    course = course_factory()
    review = Review(
        user=user, course=course, text="Great course", rating=bad)
    with pytest.raises(ValidationError):
        review.full_clean()


# ---------- uniqueness & ordering ----------

@pytest.mark.django_db
def test_review_unique_per_user_per_course(user, course_factory):
    """A user can leave at most one review per course (UniqueConstraint)."""
    course = course_factory()
    Review.objects.create(
        user=user,
        course=course,
        text='first',
        rating=5
    )

    with pytest.raises(IntegrityError):
        Review.objects.create(
            user=user,
            course=course,
            text='second',
            rating=2
        )


@pytest.mark.django_db
def test_review_ordering_newest_first(course_factory, user_factory):
    """Meta.ordering = ('-created_at',) returns newest first."""
    course = course_factory()
    user_1 = user_factory()
    user_2 = user_factory()
    older = Review.objects.create(
        user=user_1, course=course, text='old', rating=4)
    older.created_at = timezone.now() - timedelta(seconds=1)
    older.save(update_fields=['created_at'])

    newer = Review.objects.create(
        user=user_2, course=course, text='new', rating=3)

    assert list(Review.objects.all()) == [newer, older]


# ---------- deletions (CASCADE) ----------

@pytest.mark.django_db
def test_review_cascade_on_user_delete(user, course_factory):
    """Deleting the user deletes their reviews (on_delete=CASCADE)."""
    course = course_factory()
    Review.objects.create(user=user, course=course, text='d', rating=3)
    assert Review.objects.count() == 1

    user.delete()
    assert Review.objects.count() == 0


@pytest.mark.django_db
def test_review_cascade_on_course_delete(user, course_factory):
    """Deleting the course deletes its reviews (on_delete=CASCADE)."""
    course = course_factory()
    Review.objects.create(user=user, course=course, text='d', rating=2)
    assert Review.objects.count() == 1

    course.delete()
    assert Review.objects.count() == 0
