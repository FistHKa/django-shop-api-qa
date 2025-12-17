"""
Test module for the index view in the shop application.

Covers:
    - Status code and basic context payload
    - Search by title (case-insensitive) with empty-result case
    - Filtering by category (existing and non-existing)
    - Sorting: low_price / high_price / students (+ unknown falls back to default)
    - Pagination: valid page, out-of-range -> last page, non-numeric -> first page
    - Combined filters (search + category + sort)
"""

import pytest
from django.urls import reverse
from decimal import Decimal
from shop.models import Course


# ---------- basics ----------

@pytest.mark.django_db
def test_view_index_status_code(web_client):
    """Returns 200 and provides courses in context."""
    url = reverse('shop:index')
    response = web_client.get(url)

    assert response.status_code == 200
    assert 'courses' in response.context


# ---------- search ----------

@pytest.mark.django_db
def test_view_index_filters_by_search(web_client, courses):
    """Search returns only matching titles (case-insensitive)."""
    url = reverse('shop:index')
    response = web_client.get(url, {'search': 'PyThOn'})

    assert response.status_code == 200

    assert 'courses' in response.context
    items = list(response.context['courses'])
    assert len(items) == 1
    assert [course.title for course in items] == ["Python Course"]


@pytest.mark.django_db
def test_view_index_search_no_results(web_client, courses):
    """Search with no matches returns an empty list."""
    url = reverse('shop:index')
    response = web_client.get(url, {'search': 'nonexistent'})
    assert response.status_code == 200
    assert 'courses' in response.context
    assert list(response.context['courses']) == []


# ---------- category filter ----------

@pytest.mark.django_db
def test_view_index_filters_by_category(web_client, courses):
    """Filter by existing category id."""
    category = courses[2].category

    url = reverse('shop:index')
    response = web_client.get(url, {'category': str(category.id)})

    assert response.status_code == 200

    assert 'courses' in response.context
    assert 'selected_category' in response.context
    items = list(response.context['courses'])
    assert len(items) == 2
    assert all(course.category == category for course in items)
    # echo back
    assert response.context['selected_category'] == str(category.id)


@pytest.mark.django_db
def test_view_index_nonexistent_category_returns_empty(web_client, categories):
    """Numeric but non-existing category id -> empty result (per view logic)."""
    url = reverse('shop:index')
    response = web_client.get(url, {'category': 999999})
    assert response.status_code == 200
    assert 'courses' in response.context
    assert list(response.context['courses']) == []
    assert response.context['selected_category'] == '999999'


@pytest.mark.django_db
def test_view_index_ignores_non_digit_category(web_client, courses):
    """Non-digit category value -> filter ignored and all courses returned."""
    url = reverse('shop:index')
    response = web_client.get(url, {'category': 'abc'})
    assert response.status_code == 200
    assert 'courses' in response.context
    assert len(list(response.context['courses'])) == 4
    assert response.context['selected_category'] == 'abc'


# ---------- sorting ----------

@pytest.mark.django_db
@pytest.mark.parametrize(
    "sort_option, expected_order",
    [
        ('low_price', ['Cheap', 'Less Popular', 'Popular', 'Expensive']),
        ('high_price', ['Expensive', 'Popular', 'Less Popular', 'Cheap']),
        ('students', ['Popular', 'Cheap', 'Expensive', 'Less Popular']),
    ],
)
def test_view_index_sorting(web_client, sort_option, expected_order, course_factory):
    """
    Using parameterization to check that the course list is sorted
    correctly based on different query parameters: by low price, high price,
    or number of students.
    """
    course_1 = course_factory(
        title='Cheap', price=Decimal('50'), students_qty=10)
    course_2 = course_factory(
        title='Expensive', price=Decimal('150'), students_qty=5)
    course_3 = course_factory(
        title='Popular', price=Decimal('100'), students_qty=30)
    course_4 = course_factory(
        title='Less Popular', price=Decimal('80'), students_qty=1)

    url = reverse('shop:index')
    response = web_client.get(url, {'sort': f'{sort_option}'})
    courses = list(response.context['courses'])

    # Extract just titles for checking order
    titles = [course.title for course in courses]
    assert titles == expected_order


@pytest.mark.django_db
def test_view_index_unknown_sort_falls_back_to_default_order(web_client, course_factory):
    """Unknown sort value -> default ordering ('-id', newest first)."""
    course_1 = course_factory(title='A', price=Decimal('50'), students_qty=10)
    course_2 = course_factory(title='B', price=Decimal('150'), students_qty=5)
    course_3 = course_factory(title='C', price=Decimal('100'), students_qty=30)

    url = reverse('shop:index')
    response = web_client.get(url, {'sort': 'unknown'})
    courses = list(response.context['courses'])
    assert [course.id for course in courses] == [
        course_3.id, course_2.id, course_1.id]

    # normalized to empty for unknown sort
    assert response.context['sort_option'] == ''


# ---------- pagination ----------

@pytest.mark.django_db
def test_view_index_pagination(web_client, course_batch):
    """
    course_batch provides exactly 10 courses.
    Paginates (5 per page) and returns the requested page.
    """
    assert Course.objects.count() == 10

    url = reverse('shop:index')
    response = web_client.get(url, {'page': 2})
    assert response.status_code == 200
    assert 'page_obj' in response.context

    page = response.context['page_obj']
    assert page.number == 2
    assert page.has_previous() is True
    assert page.has_next() is False
    assert len(page.object_list) == 5


@pytest.mark.django_db
def test_view_index_pagination_out_of_range_returns_last_page(web_client, course_batch):
    """
    course_batch provides exactly 10 courses.
    Out-of-range numeric page -> last page (Paginator.get_page).
    """
    assert Course.objects.count() == 10

    url = reverse('shop:index')
    response = web_client.get(url, {'page': 999})
    assert response.status_code == 200
    assert 'page_obj' in response.context

    page = response.context['page_obj']
    assert page.number == page.paginator.num_pages
    assert page.has_previous() is True
    assert page.has_next() is False
    assert len(page.object_list) == 5


@pytest.mark.django_db
def test_view_index_pagination_non_numeric_returns_first_page(web_client, course_batch):
    """
    course_batch provides exactly 10 courses.
    Non-numeric page -> first page (Paginator.get_page).
    """
    assert Course.objects.count() == 10

    url = reverse('shop:index')
    response = web_client.get(url, {'page': 'abc'})
    assert response.status_code == 200
    assert 'page_obj' in response.context

    page = response.context['page_obj']
    assert page.number == 1
    assert page.has_previous() is False
    assert page.has_next() is True
    assert len(page.object_list) == 5


# ---------- combined filters ----------

@pytest.mark.django_db
def test_view_index_combined_search_category_and_sort(web_client, category_factory, course_factory):
    """
    Combined search: search + category + sort.
    Only the appropriate courses should remain and in the correct order.
    """
    category_a = category_factory(title='A')
    category_b = category_factory(title='B')

    course_factory(title="Python Basics", price=Decimal(
        '50'),  students_qty=5,  category=category_a)
    course_factory(title="Python Advanced", price=Decimal(
        '150'), students_qty=10, category=category_a)
    course_factory(title='Django',   price=Decimal('80'),
                   students_qty=20, category=category_b)

    response = web_client.get(
        reverse('shop:index'),
        {'search': 'python', 'category': str(
            category_a.id), 'sort': 'high_price'},
    )
    assert response.status_code == 200
    titles = [course.title for course in response.context['courses']]
    # Only Python from category_a and in descending order of price
    assert titles == ['Python Advanced', 'Python Basics']
