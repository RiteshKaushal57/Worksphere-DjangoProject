from django.urls import path

from apps.tasks.views import (
    TaskCreateView,
    TaskListView,
    TaskDetailView,
    TaskUpdateView,
    TaskDeleteView,
    TaskTransitionView
)


urlpatterns = [

    # Create Task
    path(
        "<int:org_id>/projects/<int:project_id>/tasks/create/",
        TaskCreateView.as_view(),
        name="task-create"
    ),

    # List Project Tasks
    path(
        "<int:org_id>/projects/<int:project_id>/tasks/",
        TaskListView.as_view(),
        name="task-list"
    ),

    # Task Details
    path(
        "<int:org_id>/projects/<int:project_id>/tasks/<int:task_id>/",
        TaskDetailView.as_view(),
        name="task-detail"
    ),

    path(
    "<int:org_id>/projects/<int:project_id>/tasks/<int:task_id>/update/",
    TaskUpdateView.as_view(),
    name="task-update"
),

path(
    "<int:org_id>/projects/<int:project_id>/tasks/<int:task_id>/delete/",
    TaskDeleteView.as_view(),
    name="task-delete"
),

path(
    "<int:org_id>/projects/<int:project_id>/tasks/<int:task_id>/transition/",
    TaskTransitionView.as_view(),
    name="task-transition"
),

]