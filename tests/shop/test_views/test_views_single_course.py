"""
Tests for for the single_course view in the shop application.

Covers:
    - GET: 200 + context payload (course, form, reviews, reviews_count, avg_rating)
    - Reviews list is newest-first; aggregates (count, average) are correct
    - POST (anonymous): redirect to login with ?next=<path>; no review created
    - POST (authenticated, valid): creates review and redirects back (PRG)
    - POST (authenticated, invalid): 200 with bound form errors; no review created
    - 404 for non-existent course
"""

import pytest
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from shop.models import Review


# ---------- GET ----------

@pytest.mark.django_db
def test_single_course_get_success(web_client, courses):
    """
    GET returns 200 and provides all context data (course, form, review, 
    reviews_count, avg_rating).
    """
    course = courses[0]

    url = reverse('shop:single_course', args=[course.id])
    response = web_client.get(url)

    assert response.status_code == 200
    assert response.context['course'] == course
    for key in ('form', 'reviews', 'reviews_count', 'avg_rating'):
        assert key in response.context


@pytest.mark.django_db
def test_single_course_404_when_course_not_found(web_client):
    """GET with an unknown id returns 404."""
    url = reverse('shop:single_course', args=[999_999])
    response = web_client.get(url)
    assert response.status_code == 404


# ---------- POST: anonymous ----------

@pytest.mark.django_db
def test_single_course_anonymous_post_redirects_to_login(web_client, courses):
    """
    Anonymous POST redirects to login page with next=<course_url> (PRG guard) 
    and does not create a review.
    """
    course = courses[0]

    url = reverse('shop:single_course', args=[course.id])
    response = web_client.post(url, {'text': 'Great!', 'rating': 4})

    assert response.status_code == 302
    assert reverse('users:login') in response['Location']
    assert f'next={url}' in response['Location']
    assert course.review.count() == 0


# ---------- POST: authenticated ----------

@pytest.mark.django_db
def test_single_course_valid_post_creates_review_and_redirects(web_auth_client, user, courses):
    """Authenticated valid POST creates a review and redirects back to the course page."""
    course = courses[0]

    url = reverse('shop:single_course', args=[course.id])
    response = web_auth_client.post(
        url, {'text': 'Great course!', 'rating': 4})

    # PRG: redirect after successful save
    assert response.status_code == 302
    assert response['Location'].endswith(url)

    # Review created with correct data
    assert course.review.count() == 1
    review = course.review.get()
    assert review.text == 'Great course!'
    assert review.user == user
    assert review.rating == 4


@pytest.mark.parametrize(
    'payload',
    [
        {'text': '', 'rating': 4},        # empty text
        {'text': 'Nice', 'rating': 0},    # below min
        {'text': 'Nice', 'rating': 6},    # above max
        {'text': 'Nice'},                 # missing rating
    ],
)
@pytest.mark.django_db
def test_single_course_invalid_post_shows_form_errors(web_auth_client, courses, payload):
    """Authenticated invalid POST keeps the page (200) and shows form errors; no review created."""
    course = courses[0]

    url = reverse('shop:single_course', args=[course.id])
    response = web_auth_client.post(url, payload)

    assert response.status_code == 200
    assert 'form' in response.context
    assert response.context['form'].errors
    assert course.review.count() == 0


# ---------- ordering & aggregates ----------

@pytest.mark.django_db
def test_single_course_reviews_order_and_aggregates(web_client, user, user_factory, courses):
    """Reviews are ordered newest-first and aggregates (count/avg) are computed correctly."""
    course = courses[0]

    older = Review.objects.create(
        user=user, course=course, text='old', rating=3)
    older.created_at = timezone.now() - timedelta(seconds=1)
    older.save(update_fields=['created_at'])

    newer = Review.objects.create(
        user=user_factory(), course=course, text='new', rating=5)

    response = web_client.get(reverse('shop:single_course', args=[course.id]))
    assert response.status_code == 200

    reviews = list(response.context['reviews'])
    assert [review.id for review in reviews] == [
        newer.id, older.id]    # newest first

    # Aggregates
    assert response.context['reviews_count'] == 2
    # avg comes back as a float
    assert response.context['avg_rating'] == pytest.approx(4.00)
