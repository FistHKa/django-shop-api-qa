"""
Tests for user-facing views in the users application.

Covers:
    - Register (GET/POST): renders template, happy path, password mismatch, username uniqueness, 
      already authenticated user.
    - Login (GET/POST): success, wrong creds, safe/unsafe `next` handling, already authenticated user.
    - Logout: POST succeeds, GET is 405.
"""

import pytest
from urllib.parse import urlparse, parse_qs
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth import REDIRECT_FIELD_NAME
from django.shortcuts import resolve_url
from django.urls import reverse

User = get_user_model()


# ---------- register ----------

@pytest.mark.django_db
def test_register_get_renders_form(web_client):
    """GET /users/register/ renders the registration template."""
    url = reverse('users:register')
    response = web_client.get(url)
    assert response.status_code == 200

    template_names = {t.name for t in response.templates}
    assert 'users/register.html' in template_names


@pytest.mark.django_db
def test_register_happy_path_creates_user_and_redirects_to_login(web_client):
    """Valid POST creates a user and redirects to the login page."""
    url = reverse('users:register')
    response = web_client.post(
        url,
        data={
            'username': 'tester',
            'email': 'tester@example.com',
            'password1': 'Test12345',
            'password2': 'Test12345'
        },
        follow=True
    )

    assert User.objects.filter(username='tester').exists()
    assert response.redirect_chain[0][1] == 302
    assert response.request['PATH_INFO'] == reverse('users:login')


@pytest.mark.django_db
def test_register_password_mismatch_is_rejected(web_client):
    """Password mismatch: form invalid with password error."""
    url = reverse('users:register')
    response = web_client.post(
        url,
        data={
            'username': 'tester',
            'email': 'tester@example.com',
            'password1': 'Test12345',
            'password2': 'Test999999'
        },
        follow=True
    )

    assert not User.objects.filter(username='tester').exists()
    assert 'password2' in response.context['form'].errors
    template_names = {t.name for t in response.templates}
    assert 'users/register.html' in template_names


@pytest.mark.django_db
def test_register_duplicate_username_is_rejected(web_client, user):
    """Duplicate username: form invalid with username error."""
    url = reverse('users:register')
    response = web_client.post(
        url,
        data={
            'username': user.username,
            'email': 'new@example.com',
            'password1': 'Test12345',
            'password2': 'Test12345'
        }
    )

    assert 'username' in response.context['form'].errors


@pytest.mark.django_db
def test_register_redirects_if_already_authenticated(web_auth_client):
    """Authenticated user is redirected to the index page."""
    response = web_auth_client.get(reverse('users:register'))
    assert response.status_code == 302
    assert response.url == resolve_url(
        settings.LOGIN_REDIRECT_URL or 'shop:index')


# ---------- login ----------

@pytest.mark.django_db
def test_login_get_renders_form(web_client):
    """GET /users/login/ renders the login template."""
    url = reverse('users:login')
    response = web_client.get(url)
    assert response.status_code == 200

    template_names = {t.name for t in response.templates}
    assert 'users/login.html' in template_names


@pytest.mark.django_db
def test_login_success_redirects_to_index_page_when_no_next(web_client, user):
    """Valid POST without `next` -> redirect to index (default)."""
    url = reverse('users:login')
    response = web_client.post(
        url,
        data={
            'username': user.username,
            'password': 'Pass12345'
        },
        follow=True
    )

    assert response.redirect_chain[0][1] == 302
    assert response.request['PATH_INFO'] == reverse('shop:index')


@pytest.mark.django_db
def test_login_with_wrong_password_shows_error(web_client, user):
    """Wrong password -> stays on page and shows error."""
    url = reverse('users:login')
    response = web_client.post(
        url,
        data={
            'username': user.username,
            'password': 'WrongPassword'
        },
        follow=True
    )

    assert response.status_code == 200
    html = response.content.decode().lower()
    assert 'correct username and password' in html or 'invalid username' in html


@pytest.mark.django_db
def test_login_respects_safe_next_only(web_client, user):
    """Safe `next` is honored; unsafe external URL is ignored."""
    login_url = reverse('users:login')

    # safe local next
    safe_next = reverse('shop:view_cart')
    response_1 = web_client.post(
        login_url,
        data={
            'username': user.username,
            'password': 'Pass12345',
            'next': safe_next
        },
        follow=True
    )
    assert response_1.request['PATH_INFO'] == safe_next

    # logout to reset session
    web_client.post(reverse('users:logout'))

    # unsafe next (external) must be ignored -> fallback to index
    unsafe_next = 'http://external.com/'
    response_2 = web_client.post(
        login_url,
        data={
            'username': user.username,
            'password': 'Pass12345',
            'next': unsafe_next
        },
        follow=True
    )
    assert response_2.request['PATH_INFO'] == resolve_url('shop:index')
    assert response_2.request['PATH_INFO'] != unsafe_next


@pytest.mark.django_db
def test_login_requires_redirect_to_login_for_anon_pages_with_next(web_client):
    """When an anonymous user hits a protected page, they are redirected to login with `next`."""
    protected = reverse('shop:view_cart')
    response = web_client.get(protected)
    assert response.status_code == 302
    parsed = urlparse(response.url)
    assert parsed.path == resolve_url('users:login')
    queryset = parse_qs(parsed.query)
    assert queryset.get(REDIRECT_FIELD_NAME) == [protected]


@pytest.mark.django_db
def test_login_redirects_if_already_authenticated(web_auth_client):
    """Authenticated user is redirected to the index page."""
    response = web_auth_client.get(reverse('users:login'))
    assert response.status_code == 302
    assert response.url == resolve_url(
        settings.LOGIN_REDIRECT_URL or 'shop:index')


# ---------- logout ----------

@pytest.mark.django_db
def test_logout_post_redirects_to_index(web_auth_client):
    """Logout works via POST and redirects to index."""
    url = reverse('users:logout')
    response = web_auth_client.post(url, follow=True)
    assert response.request['PATH_INFO'] == reverse('shop:index')


@pytest.mark.django_db
def test_logout_get_is_not_allowed(web_auth_client):
    """Logout is POST-only -> GET returns 405."""
    url = reverse('users:logout')
    response = web_auth_client.get(url)
    assert response.status_code == 405
