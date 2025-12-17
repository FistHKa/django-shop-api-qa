"""
Tests for the user-facing RegisterForm.

Covers:
    - Happy path: valid data -> is_valid + save(), email lowercased
    - Password validation: short / mismatch
    - Email validation: format, required, uniqueness (case-insensitive)
    - Username uniqueness
    - save(commit=False) sets email but does not persist
"""

import pytest
from users.forms import RegisterForm
from django.contrib.auth import get_user_model

User = get_user_model()


# ---------- happy path ----------

@pytest.mark.django_db
def test_register_form_valid_saves_user_and_lowercases_email():
    """Valid payload -> form is valid, user is saved and email is lowercased."""
    form = RegisterForm(data={
        'username': 'tester',
        'email': 'teSTeR@Example.com',
        'password1': 'Test12345',
        'password2': 'Test12345'
    })

    assert form.is_valid(), form.errors

    user = form.save()
    assert isinstance(user, User)
    assert user.username == 'tester'
    # email from form is written and normalized to lowercase
    assert user.email == 'tester@example.com'
    # password hash set (cannot be equal to raw)
    assert user.check_password('Test12345') is True


# ---------- password validation ----------

@pytest.mark.django_db
def test_register_form_short_password_is_invalid():
    """Too-short password fails validators."""
    form = RegisterForm(data={
        'username': 'tester',
        'email': 'tester@example.com',
        'password1': 'Test1',
        'password2': 'Test1'
    })

    assert not form.is_valid()
    assert 'password2' in form.errors


@pytest.mark.django_db
def test_register_form_password_mismatch_is_invalid():
    """Password mismatch -> form invalid with error on password2."""
    form = RegisterForm(data={
        'username': 'tester',
        'email': 'tester@example.com',
        'password1': 'Test12345',
        'password2': 'abcd12345'
    })

    assert not form.is_valid()
    assert 'password2' in form.errors


# ---------- email validation ----------

@pytest.mark.django_db
def test_register_form_invalid_email_format():
    """Invalid email format -> error on email field."""
    form = RegisterForm(data={
        'username': 'tester',
        'email': 'not-valid',
        'password1': 'Test12345',
        'password2': 'Test12345'
    })

    assert not form.is_valid()
    assert 'email' in form.errors


@pytest.mark.django_db
def test_register_form_email_required():
    """Empty email -> error on email field."""
    form = RegisterForm(data={
        'username': 'tester',
        'email': '',
        'password1': 'Test12345',
        'password2': 'Test12345'
    })

    assert not form.is_valid()
    assert 'email' in form.errors


@pytest.mark.django_db
def test_register_form_email_uniqueness_case_insensitive():
    """Email uniqueness is case-insensitive (clean_email uses __iexact)."""
    User.objects.create_user(
        username='old', email='tester@example.com', password='Test12345'
    )
    form = RegisterForm(data={
        'username': 'new',
        'email': 'TESTER@example.com',
        'password1': 'Tester11111',
        'password2': 'Tester11111'
    })

    assert not form.is_valid()
    assert 'email' in form.errors


# ---------- username uniqueness ----------

@pytest.mark.django_db
def test_register_form_username_uniqueness():
    """Duplicate username -> form invalid with username error."""
    User.objects.create_user(
        username='tester', email='tester@example.com', password='Test12345'
    )
    form = RegisterForm(data={
        'username': 'tester',
        'email': 'another_tester@example.com',
        'password1': 'NewTest12345',
        'password2': 'NewTest12345'
    })

    assert not form.is_valid()
    assert 'username' in form.errors


# ---------- save(commit=False) ----------

@pytest.mark.django_db
def test_register_form_save_commit_false_does_not_persist():
    """save(commit=False) sets email on instance but does not hit DB."""
    form = RegisterForm(data={
        'username': 'ghost',
        'email': 'Ghost@example.com',
        'password1': 'Test12345',
        'password2': 'Test12345'
    })

    assert form.is_valid(), form.errors
    user = form.save(commit=False)
    assert user.pk is None
    assert user.email == 'ghost@example.com'  # normalized
