"""Forms for shop application (Review)."""

from django import forms
from .models import Review
from django.core.exceptions import ValidationError


class ReviewForm(forms.ModelForm):
    """
    Model form to create/edit a review.

    Fields:
        rating (int): Must be one of `Review.RATING_CHOICES` (from 1 to 5).
        text (str): Free-form review text.

    Behavior:
        - Uses a <select> for rating and a multi-line <textarea> for text.
        - Adds Bootstrap-friendly classes to widjets for nicer stylig.
        - Trims whitespace-only input in `text`.
        - Prevents duplicate review by the same user for the same course
          if `user` and `course` are passed to the form on init.
    """

    def __init__(self, *args, user=None, course=None, **kwargs):
        """
        Accept `user` and `course` for duplicate-review validation.
        Pass them from the view.
        """
        super().__init__(*args, **kwargs)
        self._user = user
        self._course = course

    class Meta:
        model = Review
        fields = ['rating', 'text']
        labels = {
            'rating': 'Rating',
            'text': "Your review",
        }
        help_texts = {
            'rating': "Choose a score (1 = worst, 5 = best).",
        }
        error_messages = {
            'rating': {
                'required': "Please choose a rating.",
                'invalid': "Rating must be from the available choices.",
            },
            'text': {
                'required': "Please enter your review.",
            }
        }
        widgets = {
            'rating': forms.Select(
                choices=Review.RATING_CHOICES,
                attrs={
                    'class': 'form-select',
                    'style': 'width: 120px;'
                }
            ),
            'text': forms.Textarea(
                attrs={
                    'rows': 6,
                    'class': 'form-control w-80',
                    'placeholder': 'Write your review...'
                }
            ),
        }

    def clean_text(self):
        """Normalize and validate the review text (strip spaces, forbid empty)."""
        text = (self.cleaned_data.get("text") or "").strip()
        if not text:
            raise forms.ValidationError("Review text cannot be empty.")
        return text

    def clean(self):
        """
        Optionally block a second review by the same user for the same course.
        Runs only on creation (not on update) and only if both `user` and `course`
        were provided to the form.
        """
        cleaned = super().clean()
        if not self.instance.pk and self._user and self._course:
            if Review.objects.filter(user=self._user, course=self._course).exists():
                raise ValidationError(
                    "You have already submitted a review for this course.")
        return cleaned
