from django.contrib import admin
from .models import Team
# Register your models here.

@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display= ("id", "name", "created_by")
    search_fields= ("name", "created_by")