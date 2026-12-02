from django.contrib import admin
from .models import Organization, OrganizationMembership


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "created_by", "created_at")
    search_fields = ("name", "created_by__email")
    ordering = ("-created_at",)



@admin.register(OrganizationMembership)
class OrganizationMembershipAdmin(admin.ModelAdmin):
    list_display = ("id","user", "organization", "role", "joined_at")
    search_fields = ("user__email", "organization__name")
    list_filter = ("role", "joined_at")
    ordering = ("-joined_at",)