"""
Tests for `CategorySerializer`.

Covers:
    - Single-instance serialization.
    - Rejection of empty/whitespace titles.
    - List serialization via `many=True`.
    - Create (write happy-path).
    - Update (existing instance).
    - Ignore unknown/extra fields.
"""

import pytest
from api.serializers import CategorySerializer


@pytest.mark.django_db
def test_api_category_serializer_serializes_instance(category_factory):
    """Serialize a single instance with expected fields/values."""
    category = category_factory(title='Programming')
    data = CategorySerializer(category).data

    assert set(data.keys()) == {'id', 'title'}
    assert data['id'] == category.id
    assert data['title'] == 'Programming'


@pytest.mark.parametrize(
    'payload',
    [{'title': ''}, {'title': '    '}],
    ids=["empty", "whitespace"],
)
def test_api_category_serializer_rejects_empty_or_whitespace_title(payload):
    """Reject empty or whitespace-only `title`."""
    serializer = CategorySerializer(data=payload)

    assert not serializer.is_valid()
    assert 'title' in serializer.errors


@pytest.mark.django_db
def test_api_category_serializer_list_many_true(category_factory):
    """Serialize multiple categories with `many=True`."""
    cat_1 = category_factory(title='Programming')
    cat_2 = category_factory(title='Marketing')

    data = CategorySerializer([cat_1, cat_2], many=True).data

    titles = {item['title'] for item in data}
    assert titles == {'Programming', 'Marketing'}


@pytest.mark.django_db
def test_api_category_creates_valid():
    """Create a category from a valid payload."""
    serializer = CategorySerializer(data={'title': 'Programming'})
    assert serializer.is_valid(), serializer.errors

    obj = serializer.save()
    assert obj.title == 'Programming'


@pytest.mark.django_db
def test_api_category_updates_title(category_factory):
    """Update only the provided field on an existing instance."""
    cat = category_factory(title='Old')
    serializer = CategorySerializer(instance=cat, data={'title': 'New'})
    assert serializer.is_valid(), serializer.errors

    obj = serializer.save()
    assert obj.title == 'New'


@pytest.mark.django_db
def test_api_category_ignores_unknown_field():
    """Ignore unknown/extra fields in the input payload."""
    serializer = CategorySerializer(
        data={'title': 'New', 'sub_title': 'Update'})

    assert serializer.is_valid(), serializer.errors
    assert 'sub_title' not in serializer.validated_data  # extra key is dropped

    obj = serializer.save()
    assert obj.title == 'New'
