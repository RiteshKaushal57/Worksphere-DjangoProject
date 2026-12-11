from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from apps.organizations.models import (
    Organization,
    OrganizationMembership,
)


User = get_user_model()


class OrganizationForm(forms.ModelForm):

    class Meta:
        model = Organization

        fields = [
            "name",
            "description",
        ]

        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter organization name",
                "autofocus": True,
            }),

            "description": forms.Textarea(attrs={
                "class": "form-control",
                "placeholder": "Describe your organization",
                "rows": 4,
            }),
        }


class AddOrganizationMemberForm(forms.Form):

    email = forms.EmailField(
        label="Email address",
        widget=forms.EmailInput(attrs={
            "class": "form-control",
            "placeholder": "Enter registered user's email",
        })
    )

    role = forms.ChoiceField(
        label="Organization role",
        choices=[
            (OrganizationMembership.Role.ADMIN, "Admin"),
            (OrganizationMembership.Role.MEMBER, "Member"),
        ],
        widget=forms.Select(attrs={
            "class": "form-select",
        })
    )

    def __init__(self, *args, organization, allow_admin=True, **kwargs):

        super().__init__(*args, **kwargs)

        self.organization = organization
        self.user = None

        # Admins can only add ordinary members.
        if not allow_admin:
            self.fields["role"].choices = [
                (OrganizationMembership.Role.MEMBER, "Member"),
            ]

    def clean_email(self):

        email = self.cleaned_data["email"].strip().lower()

        try:
            user = User.objects.get(email__iexact=email)

        except User.DoesNotExist:
            raise ValidationError(
                "No registered user exists with this email address."
            )

        if OrganizationMembership.objects.filter(
            organization=self.organization,
            user=user
        ).exists():

            raise ValidationError(
                "This user is already a member of this organization."
            )

        self.user = user

        return user.email


class OrganizationMemberRoleForm(forms.Form):

    role = forms.ChoiceField(
        label="Organization role",
        choices=[
            (OrganizationMembership.Role.ADMIN, "Admin"),
            (OrganizationMembership.Role.MEMBER, "Member"),
        ],
        widget=forms.Select(attrs={
            "class": "form-select",
        })
    )