"""
Model factories used across the test suite.

Conventions:
    - Keep factories minimal, add Traits for variants (cheap/expensive).
    - Use SubFactory for ForeignKeys so related fields are created
      automatically if not provided.
"""

import factory
from factory import Sequence, Trait
from factory.django import DjangoModelFactory
from decimal import Decimal
from django.contrib.auth.models import User
from shop.models import Category, Course


class UserFactory(DjangoModelFactory):
    """Factory for Django's User with a hashed password and handy traits."""

    class Meta:
        model = User
        # Save inside the post_generation hook (no extra implicit save)
        skip_postgeneration_save = True

    username = Sequence(lambda n: f"user{n}")
    email = factory.LazyAttribute(lambda o: f"{o.username}@example.com")

    @factory.post_generation
    def password(self, create: bool, extracted: str | None, **_) -> None:
        """
        Runs after the instance has been created.

        - extracted: raw password passed to the factory
          (e.g. UserFactory(password='...')); defaults to 'Pass12345'.
        - create: True when the factory uses the 'create' strategy
          (the instance was saved before this hook runs).
        """
        raw = extracted or 'Pass12345'
        self.set_password(raw)
        if create:
            self.save()

    class Params:
        staff = Trait(is_staff=True)
        superuser = Trait(is_staff=True, is_superuser=True)


class CategoryFactory(DjangoModelFactory):
    """
    Category with unique title via Sequence to avoid
    DB unique collisions.
    """

    class Meta:
        model = Category

    title = Sequence(lambda n: f"Category {n}")


class CourseFactory(DjangoModelFactory):
    """
    Course with related Category; price is decimal type.
    Traits allow quick switches for price ranges.
    """

    class Meta:
        model = Course

    title = Sequence(lambda n: f"Course {n}")
    price = factory.LazyFunction(lambda: Decimal('99.99'))
    category = factory.SubFactory(CategoryFactory)

    class Params:
        cheap = Trait(price=Decimal('9.99'))
        expensive = Trait(price=Decimal('999.99'))
