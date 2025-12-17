"""
Tests for Course API (anonymous read-only; writes allowed for any authenticated user).

Covers:
- List & retrieve for anonymous users
- Filtering: category, exact price, price range (+ invalid filters)
- Search (title) and ordering (price ascending and descending)
- Pagination (PAGE_SIZE=5 from settings; out-of-range page → 404)
- Create/Update/Delete:
    * anonymous     -> 401
    * authenticated -> 201/200/204
- Validation errors (blank/whitespaces title, negative/non-numeric price, missing category)
- Nested `category_detail` is present on retrieve
"""

import pytest
from decimal import Decimal
from django.urls import reverse

# -------- List / Retrieve / Filtering / Search / Ordering --------


@pytest.mark.django_db
def test_courses_list_allows_anonymous_with_filtering(api_client, courses):
    """Anonymous list works; filter by category and exact price works."""
    url = reverse('api:courses-list')

    # Full list
    response = api_client.get(url)
    assert response.status_code == 200
    assert isinstance(response.data['results'], list)
    assert len(response.data['results']) == 4
    titles = {course['title'] for course in response.data['results']}
    assert titles == {"Python Course", 'C++',
                      "Complete Business guide", "Marketing guide"}

    # Filter by category (use category of the first course)
    category_id = courses[0].category.id
    response = api_client.get(url, {'category': category_id})
    assert response.status_code == 200
    assert isinstance(response.data['results'], list)
    assert all(course['category'] ==
               category_id for course in response.data['results'])

   # Filter by exact price
    target_price = courses[2].price  # Decimal
    response = api_client.get(url, {'price': str(target_price)})
    assert response.status_code == 200
    assert isinstance(response.data['results'], list)
    assert all(Decimal(course['price']) == target_price
               for course in response.data['results'])


@pytest.mark.django_db
def test_courses_list_as_authenticated_user(token_api_client, courses):
    """An authenticated list also works."""
    url = reverse('api:courses-list')

    response = token_api_client.get(url)
    assert response.status_code == 200
    assert isinstance(response.data['results'], list)
    assert len(response.data['results']) == 4
    titles = {course['title'] for course in response.data['results']}
    assert titles == {"Python Course", 'C++',
                      "Complete Business guide", "Marketing guide"}


@pytest.mark.django_db
def test_courses_search_by_title(api_client, course_factory):
    """?search=python finds only matching titles (case-insensitive)."""
    course_factory(title="Python for Beginners")
    course_factory(title="C++ for All")

    url = reverse('api:courses-list')
    response = api_client.get(url, {'search': 'python'})
    assert response.status_code == 200
    filtered_list = {course['title'] for course in response.data['results']}
    assert filtered_list == {"Python for Beginners"}


@pytest.mark.django_db
def test_courses_order_by_price(api_client, course_factory):
    """Ordering by price ascending/descending."""
    course_factory(price='40.99')
    course_factory(price='23.99')
    course_factory(price='70.00')

    url = reverse('api:courses-list')

    response_asc = api_client.get(url, {'ordering': 'price'})
    assert response_asc.status_code == 200
    assert [course['price'] for course in response_asc.data['results']] == [
        '23.99', '40.99', '70.00']

    response_desc = api_client.get(url, {'ordering': '-price'})
    assert response_desc.status_code == 200
    assert [course['price'] for course in response_desc.data['results']] == [
        '70.00', '40.99', '23.99']


@pytest.mark.django_db
def test_courses_filter_by_price_range(api_client, course_factory):
    """Price range filter: min-only, max-only, and equal-bounds are inclusive."""
    course_factory(price='40.99')
    course_factory(price='23.99')
    course_factory(price='70.00')

    url = reverse('api:courses-list')

    # Price range filter with `price_min` and `price_max`
    response_range = api_client.get(
        url, {'price_min': '23.99', 'price_max': '40.99'})
    assert response_range.status_code == 200
    prices = {course['price'] for course in response_range.data['results']}
    assert prices == {'23.99', '40.99'}

    # Price range filter with only `price_min`
    response_p_min = api_client.get(url, {'price_min': '50.00'})
    assert response_p_min.status_code == 200
    prices = {course['price'] for course in response_p_min.data['results']}
    assert prices == {'70.00'}

    # Price range filter with only `price_max`
    response_p_max = api_client.get(url, {'price_max': '50.00'})
    assert response_p_max.status_code == 200
    prices = {course['price'] for course in response_p_max.data['results']}
    assert prices == {'23.99', '40.99'}

    # Price range filter with `price_min` == `price_max`
    response_equal = api_client.get(
        url, {'price_min': '23.99', 'price_max': '23.99'})
    assert response_equal.status_code == 200
    prices = {course['price'] for course in response_equal.data['results']}
    assert prices == {'23.99'}


@pytest.mark.django_db
def test_courses_filter_by_category_and_price_range(api_client, categories, course_factory):
    """Combined filters (category + price range)."""
    category_a, category_b = categories
    course_factory(category=category_a, price='40.99')
    course_factory(category=category_a, price='23.99')
    course_factory(category=category_b, price='70.00')

    url = reverse('api:courses-list')

    response = api_client.get(
        url, {'category': category_a.id, 'price_min': '25.00', 'price_max': '80.00'})
    assert response.status_code == 200
    data = response.data['results']
    assert len(
        data) == 1 and data[0]['category'] == category_a.id and data[0]['price'] == '40.99'


@pytest.mark.django_db
def test_courses_list_invalid_filters_return_empty_or_400(api_client):
    """
    Invalid filters: non-existing category -> empty; wrong type -> 400;
    non-existing price -> empty.
    """
    url = reverse('api:courses-list')

    # Non-existing category id -> empty list
    response = api_client.get(url, {"category": 99099})
    assert response.status_code == 200
    assert response.data['results'] == []

    # Invalid category type -> 400 (django-filter validation)
    response = api_client.get(url, {'category': 'abc12'})
    assert response.status_code == 400

    # Non-existing price -> empty list
    response = api_client.get(url, {'price': '99999.00'})
    assert response.status_code == 200
    assert response.data['results'] == []


@pytest.mark.django_db
def test_courses_retrieve_returns_category_detail(api_client, course_factory, category_factory):
    """Retrieve includes nested `category_detail` matching the ForeignKey."""
    category = category_factory(title='Programming')
    course = course_factory(category=category, title='Python')

    url = reverse('api:courses-detail', args=[course.id])
    response = api_client.get(url)

    assert response.status_code == 200
    assert response.data['category'] == category.id
    assert response.data['category_detail'] == {
        'id': category.id, 'title': 'Programming'}

# -------- Pagination --------


@pytest.mark.django_db
def test_courses_list_pagination(api_client, course_factory):
    """First page has PAGE_SIZE (5) items; second page is the rest."""
    course_factory.create_batch(10)
    url = reverse('api:courses-list')

    # Page 1
    response = api_client.get(url)
    assert response.status_code == 200
    assert response.data['count'] == 10
    assert len(response.data['results']) == 5
    assert response.data['previous'] is None
    assert response.data['next'] is not None

    # Page 2
    response2 = api_client.get(response.data['next'])
    assert response2.status_code == 200
    assert len(response2.data['results']) == 5
    assert response2.data['previous'] is not None
    assert response2.data['next'] is None


@pytest.mark.django_db
def test_courses_pagination_out_of_range(api_client, course_factory):
    """Out-of-range page returns 404 Not Found (PageNumberPagination)."""
    course_factory.create_batch(6)  # 2 pages

    url = reverse('api:courses-list')
    response = api_client.get(url, {'page': 3})
    assert response.status_code == 404

# -------- Create --------


@pytest.mark.django_db
def test_create_course_unauthorized(api_client, category_factory):
    """Anonymous POST -> 401 Unauthorized."""
    category = category_factory()
    url = reverse('api:courses-list')
    response = api_client.post(
        url, {'title': 'Python course', 'price': '129.88', 'category': category.id}, format='json')
    assert response.status_code == 401


@pytest.mark.django_db
def test_create_course_authenticated(auth_api_client, category_factory):
    """Authenticated POST -> 201 Created."""
    category = category_factory()

    url = reverse('api:courses-list')

    response = auth_api_client.post(
        url, {'title': 'Python course', 'price': '129.88', 'category': category.id}, format='json')
    assert response.status_code == 201
    assert response.data['title'] == "Python course"
    assert Decimal(response.data['price']) == Decimal('129.88')
    assert response.data['category'] == category.id


@pytest.mark.django_db
def test_create_course_rejects_non_numeric_price(auth_api_client, category_factory):
    """Authenticated POST with non-numeric price -> 400."""
    category = category_factory()

    url = reverse('api:courses-list')

    response = auth_api_client.post(
        url, {'title': 'Python course', 'price': 'abc', 'category': category.id}, format='json')
    assert response.status_code == 400
    assert 'price' in response.data


@pytest.mark.django_db
@pytest.mark.parametrize(
    'payload, error_field',
    [
        ({'title': '', 'category': '', 'price': '199.99'}, 'title'),
        ({'title': '   ', 'category': '', 'price': '199.99'}, 'title'),
        ({'title': 'Python', 'category': '', 'price': '-10.00'}, 'price'),
        ({'title': 'Python', 'price': '199.99'}, 'category'),
    ],
    ids=['blank-title', 'whitespace-title',
         'negative-price', 'missing-category']
)
def test_create_course_with_invalid_data_returns_400(auth_api_client, categories, payload, error_field):
    """Authenticated POST with invalid data -> 400 Bad Request (field-specific error)."""
    payload = payload.copy()
    if 'category' in payload:
        payload['category'] = categories[0].id

    url = reverse('api:courses-list')
    response = auth_api_client.post(url, payload, format='json')
    assert response.status_code == 400
    assert error_field in response.data

# -------- Update --------


@pytest.mark.django_db
def test_update_course_unauthorized(api_client, course_factory):
    """Anonymous PUT -> 401 Unauthorized."""
    course = course_factory()
    url = reverse('api:courses-detail', args=[course.id])
    response = api_client.put(
        url, {'title': 'New course', 'price': '99.99', 'category': course.category.id}, format='json')
    assert response.status_code == 401


@pytest.mark.django_db
def test_update_course_authenticated(auth_api_client, course_factory):
    """Authenticated PUT -> 200 OK and updates title."""
    course = course_factory(title="Old course")
    url = reverse('api:courses-detail', args=[course.id])
    response = auth_api_client.put(
        url, {'title': 'New course', 'price': '99.99', 'category': course.category.id}, format='json')
    assert response.status_code == 200
    assert response.data['title'] == "New course"

# -------- Delete --------


@pytest.mark.django_db
def test_delete_course_unauthorized(api_client, courses):
    """Anonymous DELETE -> 401 Unauthorized."""
    course = courses[0]
    url = reverse('api:courses-detail', args=[course.id])
    response = api_client.delete(url)
    assert response.status_code == 401


@pytest.mark.django_db
def test_delete_course_authenticated(auth_api_client, api_client, courses):
    """Authenticated DELETE -> 204 No Content; GET afterwards -> 404."""
    course = courses[0]
    url = reverse('api:courses-detail', args=[course.id])

    response = auth_api_client.delete(url)
    assert response.status_code == 204

    response_get = api_client.get(url)
    assert response_get.status_code == 404
