"""
Tests for Category model.

Covers:
    - __str__  returns title
    - created_at auto timestamp
    - default ordering (-created_at)
"""

import pytest
from django.utils import timezone
from datetime import datetime
from shop.models import Category


@pytest.mark.django_db
def test_category_str(category_factory):
    """__str__ returns the category title."""
    category = category_factory(title='Programming')
    assert str(category) == 'Programming'


@pytest.mark.django_db
def test_category_created_at_auto(category_factory):
    """created_at is auto-populated"""
    category = category_factory()
    assert isinstance(category.created_at, datetime)


@pytest.mark.django_db
def test_category_default_ordering(category_factory):
    """Default ordering is -created_at (newer first)."""
    older = category_factory(
        title='Old', created_at=timezone.now() - timezone.timedelta(seconds=1))
    newer = category_factory(title='New', created_at=timezone.now())

    queryset = list(Category.objects.all())   # ordering = ('-created_at',)
    assert queryset[0] == newer and queryset[1] == older
