from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import QueueSettings


class CustomerSignUpForm(UserCreationForm):
    """Public registration form. New accounts can only be customers."""

    field_order = ["username", "password1", "password2"]

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username",)


class AdminUserCreateForm(UserCreationForm):
    """Admin form for creating a customer or a staff account."""

    field_order = ["username", "role", "password1", "password2"]

    role = forms.ChoiceField(
        choices=[
            ("customer", "Customer"),
            ("staff", "Staff"),
        ],
        widget=forms.Select,
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username",)

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_staff = self.cleaned_data["role"] == "staff"
        user.is_superuser = False

        if commit:
            user.save()

        return user


class QueueSettingsForm(forms.ModelForm):
    """Admin form for opening/closing the queue and posting a message."""

    class Meta:
        model = QueueSettings
        fields = ("is_open", "announcement")
        widgets = {
            "announcement": forms.TextInput(
                attrs={"placeholder": "e.g. We are back at 1:00 PM"}
            ),
        }
