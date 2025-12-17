"""User-facing Django forms (registration, etc.)."""

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

User = get_user_model()


class RegisterForm(UserCreationForm):
    """
    Registration form extending Django's `UserCreationForm`.

    Adds:
        email (EmailField, required): Collected during sign up.

    Validation:
        - Ensure the email is unique (case-insensitive).

    Saving:
        - Overrides `save` to write the provided email into the user
          instance, because the base `UserCreationForm` does not do this.
    """
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def clean_email(self) -> str:
        """Validate that the email is unique regardless of case."""
        email = self.cleaned_data['email'].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("This email is already registered.")
        return email

    def save(self, commit: bool = True):
        """
        Create the user and assign the email.

        Args:
            commit: If True (default) the instance is saved immediately.

        Returns:
            The newly created user.
        """
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
        return user
