from django.urls import path

from .views import (
    CommentListCreateView,
    CommentUpdateView,
    CommentDeleteView,
    AttachmentListCreateView,
    AttachmentDownloadView,
    ActivityLogListView
)


urlpatterns = [
    path(
        "organizations/<int:org_id>/projects/<int:project_id>/tasks/<int:task_id>/comments/",
        CommentListCreateView.as_view(),
        name="comment-list-create"
    ),

    path(
        "organizations/<int:org_id>/projects/<int:project_id>/tasks/<int:task_id>/comments/<int:pk>/update/",
        CommentUpdateView.as_view(),
        name="comment-update"
    ),

    path(
        "organizations/<int:org_id>/projects/<int:project_id>/tasks/<int:task_id>/comments/<int:pk>/delete/",
        CommentDeleteView.as_view(),
        name="comment-delete"
    ),
    path(
        "organizations/<int:org_id>/projects/<int:project_id>/tasks/<int:task_id>/attachments/",
        AttachmentListCreateView.as_view(),
        name="attachment-list-create"
    ),

    path(
        "organizations/<int:org_id>/projects/<int:project_id>/tasks/<int:task_id>/attachments/<int:attachment_id>/download/",
        AttachmentDownloadView.as_view(),
        name="attachment-download"
    ),
    path(
    "organizations/<int:org_id>/projects/<int:project_id>/tasks/<int:task_id>/activity/",
    ActivityLogListView.as_view(),
    name="task-activity"
),
]