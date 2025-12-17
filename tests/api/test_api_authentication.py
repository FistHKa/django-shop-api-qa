"""
Unit tests for custom permission classes.

Covers:
- ReadOnlyOrAuthenticated:
    * anonymous   -> SAFE methods allowed; unsafe denied
    * authenticated -> unsafe allowed
- IsAdminOrReadOnly:
    * anonymous          -> SAFE allowed; unsafe denied
    * authenticated user -> unsafe denied
    * admin (staff OR superuser) -> unsafe allowed
"""

import pytest
from django.contrib.auth.models import AnonymousUser
from rest_framework.permissions import SAFE_METHODS
from rest_framework.test import APIRequestFactory
from api.authentication import ReadOnlyOrAuthenticated, IsAdminOrReadOnly


# -------- helper --------

factory = APIRequestFactory()


def make_request(method: str):
    """Bare request object (no middleware/auth)."""
    return factory.generic(method, '/test-url/')


# ---------- ReadOnlyOrAuthenticated ----------

@pytest.mark.parametrize('method', SAFE_METHODS)  # GET, HEAD, OPTIONS
def test_readonly_allows_safe_methods_for_anonymous(method):
    """Anonymous can use safe methods (GET/HEAD/OPTIONS)."""
    request = make_request(method)
    request.user = AnonymousUser()

    permission = ReadOnlyOrAuthenticated()
    assert permission.has_permission(request, None)


@pytest.mark.parametrize('method', ['POST', 'PUT', 'DELETE', 'PATCH'])
def test_readonly_denies_unsafe_methods_for_anonymous(method):
    """Anonymous is denied for unsafe methods (POST/PUT/PATCH/DELETE)."""
    request = make_request(method)
    request.user = AnonymousUser()

    permission = ReadOnlyOrAuthenticated()
    assert not permission.has_permission(request, None)


@pytest.mark.parametrize('method', ['POST', 'PUT', 'DELETE', 'PATCH'])
def test_readonly_allows_unsafe_methods_for_authenticated(method):
    """Authenticated user is allowed for unsafe methods."""
    request = make_request(method)

    class AuthUser:
        is_authenticated = True
    request.user = AuthUser()

    permission = ReadOnlyOrAuthenticated()
    assert permission.has_permission(request, None)


# ---------- IsAdminOrReadOnly ----------

@pytest.mark.parametrize('method', SAFE_METHODS)  # GET, HEAD, OPTIONS
def test_admin_or_readonly_allows_safe_methods_for_anonymous(method):
    """Anonymous can still use safe methods under IsAdminOrReadOnly."""
    request = make_request(method)
    request.user = AnonymousUser()

    permission = IsAdminOrReadOnly()
    assert permission.has_permission(request, None)


@pytest.mark.parametrize('method', ['POST', 'PUT', 'DELETE', 'PATCH'])
def test_admin_or_readonly_denies_unsafe_methods_for_anonymous(method):
    """Anonymous cannot write under IsAdminOrReadOnly."""
    request = make_request(method)
    request.user = AnonymousUser()

    permission = IsAdminOrReadOnly()
    assert not permission.has_permission(request, None)


@pytest.mark.parametrize('method', ['POST', 'PUT', 'DELETE', 'PATCH'])
def test_admin_or_readonly_denies_unsafe_methods_for_non_admin(method):
    """Authenticated non-admin also cannot write (needs staff/superuser)."""
    request = make_request(method)

    class AuthUser:
        is_authenticated = True
        is_staff = False
        is_superuser = False
    request.user = AuthUser()

    permission = IsAdminOrReadOnly()
    assert not permission.has_permission(request, None)


@pytest.mark.parametrize('method', ['POST', 'PUT', 'DELETE', 'PATCH'])
def test_admin_or_readonly_allows_unsafe_methods_for_staff(method):
    """Staff can write."""
    request = make_request(method)

    class AuthAdminUser:
        is_authenticated = True
        is_staff = True
    request.user = AuthAdminUser()

    permission = IsAdminOrReadOnly()
    assert permission.has_permission(request, None)


@pytest.mark.parametrize('method', ['POST', 'PUT', 'DELETE', 'PATCH'])
def test_admin_or_readonly_allows_unsafe_methods_for_superuser(method):
    """Superuser can write."""
    request = make_request(method)

    class AuthAdminUser:
        is_authenticated = True
        is_staff = True
        is_superuser = True
    request.user = AuthAdminUser()

    permission = IsAdminOrReadOnly()
    assert permission.has_permission(request, None)
