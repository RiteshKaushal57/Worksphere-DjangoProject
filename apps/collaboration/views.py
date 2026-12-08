from django.shortcuts import get_object_or_404
from django.http import FileResponse
from django.db import transaction


from rest_framework import generics
from rest_framework.exceptions import PermissionDenied
from rest_framework.views import APIView


from apps.tasks.models import Task
from apps.projects.models import ProjectMembership
from apps.organizations.models import OrganizationMembership


from .models import Comment, Attachment, ActivityLog
from .serializers import CommentSerializer, AttachmentSerializer, ActivityLogSerializer
from .services import create_activity

def get_accessible_task(request, org_id, project_id, task_id):

    task = get_object_or_404(
        Task.objects.filter(
            project_id=project_id,
            project__organization_id=org_id
        ),
        id=task_id
    )

    is_project_member = ProjectMembership.objects.filter(
        project_id=project_id,
        user=request.user
    ).exists()

    if not is_project_member:
        raise PermissionDenied("You do not have access to this task.")

    return task


class CommentListCreateView(generics.ListCreateAPIView):

    serializer_class = CommentSerializer

    def get_queryset(self):

        task = get_accessible_task(
            self.request,
            self.kwargs["org_id"],
            self.kwargs["project_id"],
            self.kwargs["task_id"]
        )

        return Comment.objects.filter(task=task).select_related("author")

    def perform_create(self, serializer):

        task = get_accessible_task(
        self.request,
        self.kwargs["org_id"],
        self.kwargs["project_id"],
        self.kwargs["task_id"]
        )

        with transaction.atomic():

            comment = serializer.save(
            task=task,
            author=self.request.user
            )

            create_activity(
            organization=task.project.organization,
            project=task.project,
            task=task,
            actor=self.request.user,
            action=ActivityLog.Action.COMMENT_ADDED,
            summary=f"Added a comment to task: {task.title}",
            metadata={
                "comment_id": comment.id
            }
        )


class CommentUpdateView(generics.UpdateAPIView):

    serializer_class = CommentSerializer

    def get_queryset(self):

        task = get_accessible_task(
            self.request,
            self.kwargs["org_id"],
            self.kwargs["project_id"],
            self.kwargs["task_id"]
        )

        return Comment.objects.filter(
            task=task,
            author=self.request.user
        )

    def perform_update(self, serializer):
        serializer.save(is_edited=True)


class CommentDeleteView(generics.DestroyAPIView):

    def get_queryset(self):

        task = get_accessible_task(
            self.request,
            self.kwargs["org_id"],
            self.kwargs["project_id"],
            self.kwargs["task_id"]
        )

        return Comment.objects.filter(
            task=task,
            author=self.request.user
        )


def get_accessible_task(request, org_id, project_id, task_id):

    task = get_object_or_404(
        Task.objects.filter(
            project_id=project_id,
            project__organization_id=org_id
        ),
        id=task_id
    )

    is_owner_or_admin = OrganizationMembership.objects.filter(
        organization_id=org_id,
        user=request.user,
        role__in=["OWNER", "ADMIN"]
    ).exists()

    is_project_member = ProjectMembership.objects.filter(
        project_id=project_id,
        user=request.user
    ).exists()

    if not (is_owner_or_admin or is_project_member):
        raise PermissionDenied(
            "You do not have permission to access this task."
        )

    return task

class AttachmentListCreateView(generics.ListCreateAPIView):

    serializer_class = AttachmentSerializer

    def get_queryset(self):

        task = get_accessible_task(
            self.request,
            self.kwargs["org_id"],
            self.kwargs["project_id"],
            self.kwargs["task_id"]
        )

        return Attachment.objects.filter(
            task=task
        ).select_related("uploaded_by")

    def perform_create(self, serializer):
        task = get_accessible_task(
        self.request,
        self.kwargs["org_id"],
        self.kwargs["project_id"],
        self.kwargs["task_id"]
        )

        uploaded_file = self.request.FILES["file"]

        with transaction.atomic():
            attachment = serializer.save(
                task=task,
                uploaded_by=self.request.user,
                original_filename=uploaded_file.name,
                content_type=uploaded_file.content_type,
                size_bytes=uploaded_file.size
            )

            create_activity(
                organization=task.project.organization,
                project=task.project,
                task=task,
                actor=self.request.user,
                action=ActivityLog.Action.ATTACHMENT_UPLOADED,
                summary=f"Uploaded an attachment to task: {task.title}",
                metadata={
                "attachment_id": attachment.id,
                "filename": attachment.original_filename
            }
        )

class AttachmentDownloadView(APIView):

    def get(self, request, org_id, project_id, task_id, attachment_id):

        task = get_accessible_task(
            request,
            org_id,
            project_id,
            task_id
        )

        attachment = get_object_or_404(
            Attachment,
            id=attachment_id,
            task=task
        )

        return FileResponse(
            attachment.file.open("rb"),
            as_attachment=True,
            filename=attachment.original_filename
        )

class ActivityLogListView(generics.ListAPIView):

    serializer_class = ActivityLogSerializer

    def get_queryset(self):

        task = get_accessible_task(
            self.request,
            self.kwargs["org_id"],
            self.kwargs["project_id"],
            self.kwargs["task_id"]
        )

        return ActivityLog.objects.filter(
            task=task
        ).select_related("actor").order_by("-created_at")    


