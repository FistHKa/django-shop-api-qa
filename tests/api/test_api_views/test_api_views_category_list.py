"""
Tests for Category API (anonymous read-only; writes allowed for admins only).

Covers:
- List allows anonymous users
- Retrieve returns a single category by ID
- Pagination (PAGE_SIZE=5)
- Anonymous write attempts -> 401
- Authenticated non-admin write attempts -> 403
- Admin can create/update/delete (201/200/204)
"""

import pytest
from django.urls import reverse


# ---------- Read-only for everyone ----------


@pytest.mark.django_db
def test_category_list_allows_anonymous(api_client, categories):
    """Return category list to an anonymous user."""
    cat1 = categories[0]
    cat2 = categories[1]
    url = reverse('api:categories-list')

    response = api_client.get(url)

    assert response.status_code == 200
    assert isinstance(response.data['results'], list)
    assert len(response.data['results']) == 2
    titles = {category['title'] for category in response.data['results']}
    assert titles == {cat1.title, cat2.title}


@pytest.mark.django_db
def test_category_retrieve_by_id(api_client, categories):
    """Return a single category by its ID."""
    category = categories[0]
    url = reverse('api:categories-detail', args=[category.pk])

    response = api_client.get(url)

    assert response.status_code == 200
    assert response.data == {'id': category.id, 'title': category.title}


@pytest.mark.django_db
def test_category_list_pagination(api_client, category_factory):
    """Apply pagination: first page has PAGE_SIZE items (5)."""
    category_factory.create_batch(10)
    url = reverse('api:categories-list')

    response = api_client.get(url)

    assert response.status_code == 200
    assert 'results' in response.data and 'count' in response.data
    assert isinstance(response.data['results'], list)
    assert len(response.data['results']) == 5
    assert response.data['count'] == 10
    assert response.data['next'] is not None
    assert 'previous' in response.data
    assert response.data['previous'] is None

    # Follow 'next' to verify the second (last) page
    response2 = api_client.get(response.data['next'])
    assert response2.status_code == 200
    assert len(response2.data['results']) == 5
    assert response2.data['previous'] is not None
    assert response2.data['next'] is None

# ---------- Permissions: anon -> 401, user -> 403, admin -> (201/200/204) ----------


@pytest.mark.django_db
def test_category_post_unauthorized_for_anonymous(api_client):
    """Anonymous POST -> 401 Unauthorized."""
    url = reverse('api:categories-list')
    response = api_client.post(url, {'title': 'History'}, format='json')
    assert response.status_code == 401


@pytest.mark.django_db
def test_category_post_forbidden_for_non_admin(auth_api_client):
    """Authenticated non-admin POST -> 403 Forbidden."""
    url = reverse('api:categories-list')
    response = auth_api_client.post(url, {'title': 'History'}, format='json')
    assert response.status_code == 403


@pytest.mark.django_db
def test_category_post_created_for_admin(admin_api_client):
    """Admin POST -> 201 Created."""
    url = reverse('api:categories-list')
    response = admin_api_client.post(url, {'title': 'History'}, format='json')
    assert response.status_code == 201
    assert response.data['title'] == 'History'


@pytest.mark.django_db
@pytest.mark.parametrize('method', ['put', 'patch', 'delete'])
def test_category_detail_write_unauthorized_for_anonymous(api_client, categories, method):
    """Anonymous PUT/PATCH/DELETE -> 401 Unauthorized."""
    category = categories[0]
    url = reverse('api:categories-detail', args=[category.pk])

    if method == 'delete':
        response = api_client.delete(url)
    elif method == 'put':
        response = api_client.put(url, {'title': 'New'}, format='json')
    else:
        response = api_client.patch(url, {'title': 'New'}, format='json')

    assert response.status_code == 401


@pytest.mark.django_db
@pytest.mark.parametrize('method', ['put', 'patch', 'delete'])
def test_category_detail_write_forbidden_for_non_admin(auth_api_client, categories, method):
    """Authenticated non-admin PUT/PATCH/DELETE -> 403 Forbidden."""
    category = categories[0]
    url = reverse('api:categories-detail', args=[category.pk])

    if method == 'delete':
        response = auth_api_client.delete(url)
    elif method == 'put':
        response = auth_api_client.put(url, {'title': 'New'}, format='json')
    else:
        response = auth_api_client.patch(url, {'title': 'New'}, format='json')

    assert response.status_code == 403


@pytest.mark.django_db
@pytest.mark.parametrize('method', ['put', 'patch', 'delete'])
def test_category_detail_successful_updates_for_admin(admin_api_client, api_client, categories, method):
    """Admin PUT/PATCH/DELETE -> 200 OK and updates title or 204 No Content (for DELETE)."""
    category = categories[0]
    url = reverse('api:categories-detail', args=[category.pk])

    if method == 'delete':
        response = admin_api_client.delete(url)
        assert response.status_code == 204

        # verify the object is gone
        get_after = api_client.get(url)
        assert get_after.status_code == 404
    elif method == 'put':
        response = admin_api_client.put(url, {'title': 'New'}, format='json')
        assert response.status_code == 200
        assert response.data['id'] == category.id
        assert response.data['title'] == 'New'
    else:
        response = admin_api_client.patch(url, {'title': 'New'}, format='json')
        assert response.status_code == 200
        assert response.data['id'] == category.id
        assert response.data['title'] == 'New'
