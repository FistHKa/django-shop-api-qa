"""
URL routing tests for the `users` application.

Covers:
    - Each named URL can be reversed.
    - Each reversed URL resolves to the expected view function.
"""

import pytest
from django.urls import reverse, resolve
from users import views


@pytest.mark.parametrize("url_name, view, kwargs_", [
    ('register', views.register_user, None),
    ('login', views.login_user, None),
    ('logout', views.logout_user, None),
])
def test_users_urls_reverse_and_resolve(url_name, view, kwargs_):
    """Each named URL reverses and resolves to the expected view."""
    url = reverse(f'users:{url_name}', kwargs=kwargs_ or {})
    resolved = resolve(url)
    assert resolved.func == view
