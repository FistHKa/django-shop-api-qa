"""
Custom permission classes for the API.

This module contains permission classes used to control access to API endpoints.
"""

from rest_framework.permissions import BasePermission, SAFE_METHODS
from typing import Any
from rest_framework.request import Request


class IsAdminOrReadOnly(BasePermission):
    """
    Read-only for everyone (GET/HEAD/OPTIONS).
    Write (POST/PUT/PATCH/DELETE) only for staff/superuser.
    """

    def has_permission(self, request: Request, view: Any) -> bool:
        if request.method in SAFE_METHODS:  # GET, HEAD, OPTIONS
            return True
        user = request.user
        return bool(user and user.is_authenticated and (user.is_staff or user.is_superuser))


class ReadOnlyOrAuthenticated(BasePermission):
    """
    Allow read-only access for unauthenticated users, full access for authenticated.

    This permission grants read-only access (GET, HEAD, OPTIONS) to any users,
    including unauthenticated ones. For write operations (POST, PUT, DELETE, etc.),
    the user must be authenticated.

    Example:
        >>> from rest_framework.test import APIRequestFactory
        >>> factory = APIRequestFactory()
        >>> request = factory.get('/test-url/')
        >>> request.user = None
        >>> ReadOnlyOrAuthenticated().has_permission(request, None)
        True
    """

    def has_permission(self, request: Request, view: Any) -> bool:
        """
        Decides whether this request should be allowed based on HTTP method
        and authentication status.

        Args:
            request: The HTTP request object.
            view: The view that is being accessed.

        Returns:
            True if the request is allowed, False otherwise.
        """
        if request.method in SAFE_METHODS:  # GET, HEAD, OPTIONS
            return True
        return request.user and request.user.is_authenticated
