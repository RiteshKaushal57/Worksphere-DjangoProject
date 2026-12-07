from django.contrib import admin
from .models import Task

# Register your models here.
@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):

    list_display = ["title", "project", "status", "priority", "due_date"]

    search_fields = ["title", "project", "status", "priority", "due_date"]
        