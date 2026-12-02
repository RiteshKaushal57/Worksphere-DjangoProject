from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):

    ordering = ("id",)

    list_display = (
        "id",
        "email",
        "first_name",
        "last_name",
        "is_staff",
        "is_active",
    )

    search_fields = ("email", "first_name", "last_name")

    fieldsets = (
        (None, {
            "fields": ("email", "password")
        }),
        ("Personal Information", {
            "fields": ("first_name", "last_name")
        }),
        ("Permissions", {
            "fields": (
                "is_active",
                "is_staff",
                "is_superuser",
                "groups",
                "user_permissions",
            )
        }),
        ("Important Dates", {
            "fields": ("last_login", "date_joined")
        }),
    )

    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": (
                "email",
                "password1",
                "password2",
                "is_staff",
                "is_active",
            ),
        }),
    )

#     Django provides a built-in administration interface that allows administrators to manage application data without building a separate management interface. Since we created a custom User model, we need to register it with Django Admin so that administrators can manage our users through the admin panel. Instead of using the general-purpose ModelAdmin class, we're inheriting from Django's specialized UserAdmin class, which already provides user-specific functionality such as password management and permission handling.

# We're customizing the admin interface using attributes such as list_display, search_fields, and ordering. The list_display attribute controls which columns appear in the user listing, search_fields specifies which fields administrators can search, and ordering determines the default sorting. We use fieldsets to organize fields into sections when viewing or editing an existing user, while add_fieldsets controls which fields appear when creating a new user.

# By extending UserAdmin, we reuse Django's existing user administration functionality and customize its appearance and behaviour according to our application's email-based User model instead of building everything from scratch.

# Interview Perspective

# If asked how we customized Django Admin for our custom User model, we can explain that we inherited from Django's built-in UserAdmin class and registered our custom User model using @admin.register(User). We customized the displayed columns, search fields, ordering and form layouts while retaining Django's existing password and permission management functionality.