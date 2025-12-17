"""
Test module for deleting reviews in the shop application.

Covers:
    - Owner deletion (POST): succeeds, redirects to course, success message.
    - Admin deletion (POST): succeeds for any review, success message.
    - Forbidden deletion by other user (POST): review stays, error message.
    - Anonymous user: redirected to login with ?next.
    - Method validation: GET -> 405 (require_POST).
    - Non-existent review: 404.
"""

import pytest
from urllib.parse import urlparse, parse_qs
from django.contrib.auth import REDIRECT_FIELD_NAME
from django.shortcuts import resolve_url
from django.urls import reverse
from shop.models import Review


# ---------- owner deletes ----------

@pytest.mark.django_db
def test_delete_review_by_owner(web_auth_client, user, courses):
    """
    Owner can delete their own review via POST; gets redirected back to course page,
    and sees a success message.
    """
    course = courses[0]
    review = Review.objects.create(
        user=user, course=course, text="Good course", rating=4)

    url = reverse('shop:delete_review', args=[review.pk])
    response = web_auth_client.post(url, follow=True)

    # Review removed
    assert not Review.objects.filter(pk=review.pk).exists()

    # Redirects chain ends on the course page
    assert response.redirect_chain[0][1] == 302
    assert response.request['PATH_INFO'] == reverse(
        'shop:single_course', args=[course.pk])

    # flash message
    messages = [str(msg) for msg in response.context['messages']]
    assert any("Review deleted successfully" in msg for msg in messages)


# ---------- admin deletes ----------

@pytest.mark.django_db
def test_delete_review_by_admin(web_admin_client, user, courses):
    """Admin can delete any user's review; success message is shown."""
    course = courses[0]
    review = Review.objects.create(
        user=user, course=course, text="Good course", rating=4)

    url = reverse('shop:delete_review', args=[review.pk])
    response = web_admin_client.post(url, follow=True)

    assert not Review.objects.filter(pk=review.pk).exists()
    messages = [str(msg) for msg in response.context['messages']]
    assert any("Review deleted successfully" in msg for msg in messages)


# ---------- other user forbidden ----------

@pytest.mark.django_db
def test_delete_review_by_other_user_forbidden(web_auth_client, user_factory, courses):
    """
    Authenticated non-owner cannot delete someone else's review; review stays;
    error message is shown.
    """
    course = courses[0]
    owner = user_factory()
    review = Review.objects.create(
        user=owner, course=course, text="Good course", rating=4)

    url = reverse('shop:delete_review', args=[review.pk])
    response = web_auth_client.post(url, follow=True)

    # Review still exists
    assert Review.objects.filter(pk=review.pk).exists()

    # Error message
    messages = [str(msg) for msg in response.context['messages']]
    assert any("You can only delete your own reviews" in msg for msg in messages)


# ---------- anonymous redirected ----------

@pytest.mark.django_db
def test_delete_review_redirect_if_not_logged_in(web_client, user_factory, courses):
    """Anonymous user is redirected to login with ?next=<delete_url>."""
    course = courses[0]
    user = user_factory()
    review = Review.objects.create(
        user=user, course=course, text='Review', rating=5)

    url = reverse('shop:delete_review', args=[review.pk])
    response = web_client.post(url)

    assert response.status_code == 302
    parsed = urlparse(response.url)
    assert parsed.path == resolve_url('users:login')
    queryset = parse_qs(parsed.query)
    assert queryset.get(REDIRECT_FIELD_NAME) == [url]


# ---------- GET not allowed ----------

@pytest.mark.django_db
def test_delete_review_does_not_accept_get(web_auth_client, user, courses):
    """GET is not allowed (POST-only); review remains."""
    course = courses[0]
    review = Review.objects.create(
        user=user, course=course, text='Review', rating=5)

    url = reverse('shop:delete_review', args=[review.pk])
    response = web_auth_client.get(url, follow=True)

    assert response.status_code == 405
    # Review not deleted
    assert Review.objects.filter(pk=review.pk).exists()


# ---------- 404 for nonexistent ----------

@pytest.mark.django_db
def test_delete_review_nonexistent_returns_404(web_auth_client):
    url = reverse('shop:delete_review', args=[99999999])
    response = web_auth_client.post(url)
    assert response.status_code == 404
