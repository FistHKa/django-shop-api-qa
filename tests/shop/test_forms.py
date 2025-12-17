"""
Test module for ReviewForm validation in the shop application.

Covers:
    - Valid payload passes (rating in 1..5, non-empty text).
    - Text normalization: whitespace-only -> invalid; trimming keeps content.
    - Rating boundaries and choices validation.
    - Duplicate review guard on create (user+course) and skip on update.
    - Widgets, labels, help texts, and custom error messages.
"""

import pytest
from django import forms
from shop.forms import ReviewForm
from shop.models import Review


# ---------- basics ----------

@pytest.mark.django_db
def test_review_form_valid_data():
    """Valid rating + non-empty text -> form is valid and cleaned."""
    form = ReviewForm(data={'rating': 5, 'text': "Great course"})
    assert form.is_valid()
    assert form.cleaned_data['rating'] == 5
    assert form.cleaned_data['text'] == 'Great course'


@pytest.mark.django_db
@pytest.mark.parametrize('bad_rating', [-1, 0, 6, 99])
def test_review_form_invalid_rating_out_of_range(bad_rating):
    """Out-of-range rating values are rejected with 'rating' error."""
    form = ReviewForm(data={'rating': bad_rating, 'text': "Great course"})
    assert not form.is_valid()
    assert 'rating' in form.errors


@pytest.mark.django_db
@pytest.mark.parametrize('bad_text', ["", "   ", "\n\t "])
def test_review_form_text_whitespace_is_invalid(bad_text):
    """Whitespace-only text is rejected."""
    form = ReviewForm(data={'rating': 5, 'text': bad_text})
    assert not form.is_valid()
    assert 'text' in form.errors


@pytest.mark.django_db
def test_review_form_text_is_trimmed():
    """Text is trimmed of surrounding whitespace before validation/cleaned_data."""
    form = ReviewForm(data={'rating': 4, 'text': '  nice  '})
    assert form.is_valid()
    assert form.cleaned_data['text'] == 'nice'


# ---------- duplicate protection (create vs update) ----------

@pytest.mark.django_db
def test_review_form_blocks_duplicate_on_create(user, course_factory):
    """
    When both user and course are provided, creating a second review
    by the same user for the same course is blocked (non_field_errors).
    """
    course = course_factory()
    Review.objects.create(user=user, course=course, text='old', rating=4)

    form = ReviewForm(user=user, course=course, data={
                      'rating': 5, 'text': 'new'})
    assert not form.is_valid()
    # Non-field error raised in form.clean()
    non_field_errors = form.non_field_errors()
    assert non_field_errors
    assert "You have already submitted a review for this course." in non_field_errors[0]


@pytest.mark.django_db
def test_review_form_allows_update_without_duplicate_check(user, course_factory):
    """
    On update (instance.pk is set) the duplicate guard is skipped,
    so editing your own review for the same course is allowed.
    """
    course = course_factory()
    review = Review.objects.create(
        user=user, course=course, text='old', rating=3)

    form = ReviewForm(
        instance=review,
        user=user,
        course=course,
        data={'rating': 4, 'text': "updated text"},
    )
    assert form.is_valid(), form.errors
    saved = form.save()
    assert saved.text == "updated text"
    assert saved.rating == 4


# ---------- widgets / labels / help texts / messages ----------

def test_review_form_widgets_labels_and_helptexts():
    """
    Widgets have Bootstrap-friendly attrs, labels/help text are present,
    and the 'rating' field uses model choices.
    """
    form = ReviewForm()

    # labels & help_text
    assert form.fields['rating'].label == 'Rating'
    assert form.fields['text'].label == "Your review"
    assert "Choose a score (1 = worst, 5 = best)." in form.fields['rating'].help_text

    # rating select widget + choices wired from model
    rating_widget = form.fields['rating'].widget
    assert isinstance(rating_widget, forms.Select)
    assert 'form-select' in rating_widget.attrs.get('class', '')

    # text widget attrs
    text_widget = form.fields['text'].widget
    assert text_widget.attrs.get('rows') == 6
    classes = text_widget.attrs.get('class', '')
    assert 'form-control' in classes and 'w-80' in classes
    assert 'placeholder' in text_widget.attrs


@pytest.mark.django_db
def test_review_form_custom_error_messages():
    """
    Custom error messages from Meta.error_messages are exposed when fields are missing.
    """
    form = ReviewForm(data={'rating': '', 'text': ''})
    assert not form.is_valid()
    # Keys present
    assert 'rating' in form.errors and 'text' in form.errors
    # Message text
    assert any('choose' in msg.lower() or 'rating' in msg.lower()
               for msg in form.errors['rating'])
    assert any('enter' in msg.lower() or 'review' in msg.lower()
               for msg in form.errors['text'])
