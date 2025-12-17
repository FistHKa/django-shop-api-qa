"""
Global pytest fixtures for the test suite.

- Registers model factories (pytest-factoryboy).
- Users (regular/admin) shared across tests.
- Two families of clients:
    * Web clients (Django Client)  — for shop/HTML/admin.
    * API clients (DRF APIClient) — for REST API.
"""

import pytest
from decimal import Decimal
from django.test import Client
from rest_framework.test import APIClient
from rest_framework.authtoken.models import Token
from pytest_factoryboy import register
from tests.factories import UserFactory, CategoryFactory, CourseFactory

register(UserFactory)
register(CategoryFactory)
register(CourseFactory)

TEST_PASSWORD = 'Pass12345'


# ---------- Users ----------

@pytest.fixture
def user(db, user_factory):
    """Create a regular user (persisted in DB)."""
    return user_factory()


@pytest.fixture
def admin_user(db, user_factory):
    """Create a superuser (is_superuser=True, is_staff=True) with /admin access."""
    return user_factory(superuser=True)


# ---------- Web (Django) clients ----------

@pytest.fixture
def web_client() -> Client:
    """Anonymous Django test client."""
    return Client()


@pytest.fixture
def web_auth_client(user) -> Client:
    """Django client authenticated via session."""
    client = Client()
    assert client.login(username=user.username, password=TEST_PASSWORD)
    return client


@pytest.fixture
def web_admin_client(admin_user) -> Client:
    """Django client authenticated as superuser."""
    client = Client()
    assert client.login(username=admin_user.username, password=TEST_PASSWORD)
    return client


# ---------- API (DRF) clients for REST endpoints (fast style) ----------

@pytest.fixture
def api_client():
    """Anonymous DRF client (public GETs)."""
    return APIClient()


@pytest.fixture
def auth_api_client(user):
    """DRF client authenticated as regular user."""
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def admin_api_client(admin_user):
    """DRF client authenticated as admin."""
    client = APIClient()
    client.force_authenticate(user=admin_user)
    return client


# ---------- Token-based clients (integration style) ----------

@pytest.fixture
def token_api_client(user):
    """DRF client with real TokenAuth header."""
    token, _ = Token.objects.get_or_create(user=user)
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
    return client


@pytest.fixture
def admin_token_api_client(admin_user):
    """DRF admin client with real TokenAuth header."""
    token, _ = Token.objects.get_or_create(user=admin_user)
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
    return client


# ---------- Scenario data (Categories / Courses) ----------

@pytest.fixture
def categories(db, category_factory):
    """Two human-readable categories often used across tests."""
    return (
        category_factory(title='Programming'),
        category_factory(title='Marketing')
    )


@pytest.fixture
def courses(db, categories, course_factory):
    """Four courses split across two categories."""
    cat1, cat2 = categories
    course_1 = course_factory(title="Python Course",
                              price=Decimal('100.99'), category=cat1)
    course_2 = course_factory(
        title='C++', price=Decimal('120.79'), category=cat1)
    course_3 = course_factory(
        title="Complete Business guide", price=Decimal('179.58'), category=cat2)
    course_4 = course_factory(title="Marketing guide",
                              price=Decimal('147.99'), category=cat2)
    return [course_1, course_2, course_3, course_4]


@pytest.fixture
def course_batch(db, course_factory):
    """A generic batch of 10 courses when names do not matter."""
    return course_factory.create_batch(10)
