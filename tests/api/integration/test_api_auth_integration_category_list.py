"""
Integration tests for API authentication (TokenAuth).

Why integration:
- Exercise DRF auth/permission stack end-to-end (no force_authenticate).
- Use real HTTP_AUTHORIZATION header with TokenAuth.
- Verify status codes for different principals (anonymous, user, admin).

Covers:
- Anonymous write -> 401 Unauthorized
- Authenticated non-admin write -> 403 Forbidden
- Admin write -> 201 Created
- Invalid token -> 401 Unauthorized
"""

import pytest
from django.urls import reverse

pytestmark = pytest.mark.integration  # применяем маркер ко всем тестам файла


@pytest.mark.django_db
def test_post_401_for_anonymous(api_client):
    """Return 401 for anonymous POST (no credentials)."""
    url = reverse('api:categories-list')
    response = api_client.post(url, {'title': 'History'}, format='json')
    assert response.status_code == 401


@pytest.mark.django_db
def test_post_403_for_user_with_token(token_api_client):
    """Return 403 for authenticated non-admin POST."""
    url = reverse('api:categories-list')
    response = token_api_client.post(url, {'title': 'History'}, format='json')
    assert response.status_code == 403


@pytest.mark.django_db
def test_post_201_for_admin_with_token(admin_token_api_client):
    """Create a category (201) for admin with a valid token."""
    url = reverse('api:categories-list')
    response = admin_token_api_client.post(
        url, {'title': 'History'}, format='json')
    assert response.status_code == 201
    assert response.data['title'] == 'History'


@pytest.mark.django_db
def test_invalid_token_returns_401(api_client):
    """Return 401 for invalid token header."""
    url = reverse('api:categories-list')
    api_client.credentials(HTTP_AUTHORIZATION='Token invalid')
    response = api_client.post(url, {'title': 'History'}, format='json')
    assert response.status_code == 401
