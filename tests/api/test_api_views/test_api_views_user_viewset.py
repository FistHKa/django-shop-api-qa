"""
Tests for User API (admin-only read access).

Covers:
- List:
    * anonymous     -> 401
    * non-admin     -> 403
    * admin         -> 200 + paginated payload with minimal fields
- Retrieve (detail):
    * anonymous     -> 401
    * non-admin     -> 403
    * admin         -> 200 with expected fields
- Detail 404 for non-existent user (admin).
"""

import pytest
from django.urls import reverse
from rest_framework import status


# -------- List --------


@pytest.mark.django_db
def test_users_list_unauthorized_returns_401(api_client):
    """Anonymous GET list of users -> 401 Unauthorized (Token auth)."""
    url = reverse('api:users-list')
    response = api_client.get(url)
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
def test_users_list_forbidden_for_non_admin_returns_403(token_api_client):
    """Authenticated non-admin GET list of users -> 403 Forbidden (IsAdminUser)."""
    url = reverse('api:users-list')
    response = token_api_client.get(url)
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_users_list_ok_for_admin_returns_paginated_payload(admin_token_api_client, user_factory):
    """
    Admin GET list of users -> 200 + paginated {count, next, previous, results} 
    with minimal fields.
    """
    user_factory(username='John')
    user_factory(username='Adam')

    url = reverse('api:users-list')
    response = admin_token_api_client.get(url)

    assert response.status_code == status.HTTP_200_OK
    assert {'count', 'next', 'previous',
            'results'} <= set(response.data.keys())
    assert isinstance(response.data['results'], list)

    first = response.data['results'][0]
    assert set(first.keys()) == {'id', 'username', 'email'}

    usernames = {u['username'] for u in response.data['results']}
    assert {'John', 'Adam'} <= usernames

# -------- Retrieve (detail) --------


@pytest.mark.django_db
def test_user_retrieve_unauthorized_returns_401(api_client, user_factory):
    """Anonymous GET /users/{id}/ -> 401 Unauthorized."""
    user = user_factory()
    url = reverse('api:users-detail', args=[user.id])
    response = api_client.get(url)
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
def test_user_retrieve_forbidden_for_non_admin_returns_403(token_api_client, user_factory):
    """Authenticated non-admin GET /users/{id}/ -> 403 Forbidden."""
    user = user_factory()
    url = reverse('api:users-detail', args=[user.id])
    response = token_api_client.get(url)
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_user_retrieve_ok_for_admin_returns_minimal_fields(admin_token_api_client, user_factory):
    """Admin GET /users/{id}/ -> 200 with fields (id, username, email)."""
    user = user_factory(username='Adam', email='adam@example.com')
    url = reverse('api:users-detail', args=[user.id])
    response = admin_token_api_client.get(url)

    assert response.status_code == status.HTTP_200_OK
    assert set(response.data.keys()) == {'id', 'username', 'email'}
    assert response.data['id'] == user.id
    assert response.data['username'] == 'Adam'
    assert response.data['email'] == 'adam@example.com'


@pytest.mark.django_db
def test_user_retrieve_non_existent_id_returns_404_for_admin(admin_token_api_client):
    """Admin GET /users/{id}/ for non-existent id -> 404 Not Found."""
    url = reverse('api:users-detail', args=[999999])
    response = admin_token_api_client.get(url)
    assert response.status_code == status.HTTP_404_NOT_FOUND
