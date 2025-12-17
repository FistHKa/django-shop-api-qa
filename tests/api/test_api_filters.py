"""
Tests for Course list filtering (DRF + django-filter).

Covers:
- category filter (valid/invalid)
- exact price filter (valid/invalid)
- price range (min/max/both; equal bounds inclusive)
- min-only and max-only filters are inclusive
- combined filters (category + price range)
- invalid numeric types -> 400 (price/price_min/price_max)
- contradictory range (price_min > price_max) -> []
- filter + ordering (-price)
- numeric boundaries: 0.00 and 999,999.99
"""

import pytest
from decimal import Decimal
from django.urls import reverse


# -------- Basic filters --------

@pytest.mark.django_db
def test_api_filter_by_valid_category_id(api_client, categories, courses):
    """Filter by existing category ID returns only that category’s courses."""
    category = categories[0]

    url = reverse('api:courses-list')
    response = api_client.get(url, {'category': category.id})

    assert response.status_code == 200
    data = response.data['results']
    assert data and all(course['category'] == category.id for course in data)
    assert len(data) == 2   # from courses fixture


@pytest.mark.django_db
def test_api_filter_by_invalid_category_id(api_client):
    """Non-existing category -> empty list (200)."""
    url = reverse('api:courses-list')
    response = api_client.get(url, {'category': 9999})

    assert response.status_code == 200
    data = response.data['results']
    assert data == []


@pytest.mark.django_db
def test_api_filter_by_valid_price(api_client, courses):
    """Exact price filter returns only matching price."""
    price = courses[0].price    # Decimal

    url = reverse('api:courses-list')
    response = api_client.get(url, {'price': str(price)})

    assert response.status_code == 200
    data = response.data['results']
    assert data and all(Decimal(course['price']) == price for course in data)
    assert len(data) == 1


@pytest.mark.django_db
def test_api_filter_by_invalid_price(api_client):
    """Non-existing exact price -> empty list (200)."""
    url = reverse('api:courses-list')
    response = api_client.get(url, {'price': '99999.00'})

    assert response.status_code == 200
    assert response.data['results'] == []


# -------- Price range and single-bound filters --------

@pytest.mark.django_db
def test_api_filter_by_price_range(api_client, courses):
    """Inclusive range: price_min <= price <= price_max."""
    min_price = courses[0].price - Decimal('1.00')
    max_price = courses[0].price + Decimal('1.00')

    url = reverse('api:courses-list')
    response = api_client.get(
        url, {'price_min': str(min_price), 'price_max': str(max_price)})

    assert response.status_code == 200
    prices = [Decimal(course['price']) for course in response.data['results']]
    assert all(min_price <= price <= max_price for price in prices)


@pytest.mark.django_db
@pytest.mark.parametrize(
    'query, expected_prices',
    [
        ({'price_min': '40.00'}, {'40.00', '60.00'}),
        ({'price_max': '40.00'}, {'30.00', '40.00'}),
    ],
    ids=['min-only', 'max-only'],
)
def test_courses_filter_price_min_or_max_only_is_inclusive(api_client, course_factory, query, expected_prices):
    """Single-bound filters work and are inclusive."""
    course_factory(price='30.00')
    course_factory(price='40.00')
    course_factory(price='60.00')

    url = reverse('api:courses-list')
    response = api_client.get(url, query)

    assert response.status_code == 200
    prices = {item['price'] for item in response.data['results']}
    assert prices == expected_prices


@pytest.mark.django_db
def test_filter_by_category_and_price(api_client, courses):
    """Combine category + upper price bound."""
    max_price = courses[1].price + Decimal('5.00')

    url = reverse('api:courses-list')
    response = api_client.get(url, {
        'category': courses[0].category.id,
        'price_max': str(max_price),
    })

    assert response.status_code == 200
    data = response.data['results']
    assert len(data) == 2
    assert all(Decimal(course['price']) <= max_price for course in data)
    assert all(course['category'] == courses[0].category.id for course in data)


# -------- Edge cases / errors --------

@pytest.mark.django_db
@pytest.mark.parametrize('param', ['price', 'price_min', 'price_max'])
def test_filter_price_params_invalid_type_returns_400(api_client, param):
    """Typing error for numeric filters -> 400 from django-filter."""
    url = reverse('api:courses-list')
    response = api_client.get(url, {param: 'abc'})
    assert response.status_code == 400


@pytest.mark.django_db
def test_filter_price_range_min_greater_than_max_returns_empty(api_client):
    """Contradictory range (min > max) yields empty result (200)."""
    url = reverse('api:courses-list')
    response = api_client.get(
        url, {'price_min': '200.00', 'price_max': '100.00'})
    assert response.status_code == 200
    assert response.data['results'] == []


@pytest.mark.django_db
def test_filter_with_ordering_by_price_desc(api_client, category_factory, course_factory):
    """Filter + ordering should return correctly ordered results."""
    category = category_factory()
    course_factory(category=category, price='30.00')
    course_factory(category=category, price='40.00')
    course_factory(category=category, price='60.00')

    url = reverse('api:courses-list')
    response = api_client.get(
        url, {'category': category.id, 'ordering': '-price'})

    assert response.status_code == 200
    assert [course['price']
            for course in response.data['results']] == ['60.00', '40.00', '30.00']


# -------- Numeric boundaries --------

@pytest.mark.django_db
def test_filter_accepts_zero_price_exact_and_range(api_client, course_factory):
    """Price boundary at 0.00 works for exact and range queries."""
    course_factory(price='0.00')
    course_factory(price='40.00')
    url = reverse('api:courses-list')

    # exact 0.00
    response_exact = api_client.get(url, {'price': '0.00'})
    assert response_exact.status_code == 200
    prices_exact = {course['price']
                    for course in response_exact.data['results']}
    assert prices_exact == {'0.00'}

    # range up to 0.00 (max only)
    response_range = api_client.get(url, {'price_max': '0.00'})
    assert response_range.status_code == 200
    prices_range = {course['price']
                    for course in response_range.data['results']}
    assert prices_range == {'0.00'}


@pytest.mark.django_db
def test_filter_accepts_upper_price_boundary(api_client, course_factory):
    """Upper boundary 999,999.99 (DecimalField max_digits=8, dp=2) is filterable."""
    course_factory(price='999999.99')
    course_factory(price='10.00')

    url = reverse('api:courses-list')
    response = api_client.get(url, {'price': '999999.99'})

    assert response.status_code == 200
    prices = {course['price'] for course in response.data['results']}
    assert prices == {'999999.99'}
