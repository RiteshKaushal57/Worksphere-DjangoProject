from django.contrib import admin
from .models import Project, ProjectMembership
# Register your models here.

@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):

    model = Project

    list_display = ["id", "name", "status", "created_by"]

@admin.register(ProjectMembership)
class ProjectMmermbership(admin.ModelAdmin):

    model = ProjectMembership

    list_display = ["id", "project", "user", "role", "added_by"]
