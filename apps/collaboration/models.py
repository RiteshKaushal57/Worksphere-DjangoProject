from django.db import models
from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.core.exceptions import ValidationError
import uuid
from pathlib import Path


class Comment(models.Model):
    task = models.ForeignKey(
        "tasks.Task",
        on_delete=models.CASCADE,
        related_name="comments"
    )

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="task_comments"
    )

    body = models.TextField()

    is_edited = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Comment by {self.author} on {self.task}"


MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

ALLOWED_EXTENSIONS = [
    "pdf",
    "doc",
    "docx",
    "xls",
    "xlsx",
    "png",
    "jpg",
    "jpeg",
    "txt",
]


def validate_file_size(file):
    if file.size > MAX_FILE_SIZE:
        raise ValidationError("File size cannot exceed 10 MB.")

def task_attachment_upload_path(instance, filename):
    extension = Path(filename).suffix.lower()
    unique_filename = f"{uuid.uuid4().hex}{extension}"

    return f"task_attachments/{unique_filename}"


class Attachment(models.Model):

    task = models.ForeignKey(
        "tasks.Task",
        on_delete=models.CASCADE,
        related_name="attachments"
    )

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="task_attachments"
    )

    file = models.FileField(
        upload_to=task_attachment_upload_path,
        validators=[
            FileExtensionValidator(allowed_extensions=ALLOWED_EXTENSIONS),
            validate_file_size,
        ]
    )

    original_filename = models.CharField(max_length=255)

    content_type = models.CharField(max_length=100)

    size_bytes = models.PositiveBigIntegerField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.original_filename



class ActivityLog(models.Model):

    class Action(models.TextChoices):
        PROJECT_CREATED = "PROJECT_CREATED", "Project Created"
        PROJECT_STATUS_CHANGED = "PROJECT_STATUS_CHANGED", "Project Status Changed"
        MEMBER_ADDED = "MEMBER_ADDED", "Member Added"

        TASK_CREATED = "TASK_CREATED", "Task Created"
        TASK_DELETED = "TASK_DELETED", "Task Deleted"
        TASK_ASSIGNED = "TASK_ASSIGNED", "Task Assigned"
        DUE_DATE_CHANGED = "DUE_DATE_CHANGED", "Due Date Changed"
        TASK_STATUS_CHANGED = "TASK_STATUS_CHANGED", "Task Status Changed"

        COMMENT_ADDED = "COMMENT_ADDED", "Comment Added"
        ATTACHMENT_UPLOADED = "ATTACHMENT_UPLOADED", "Attachment Uploaded"

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="activity_logs"
    )

    project = models.ForeignKey(
        "projects.Project",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="activity_logs"
    )

    task = models.ForeignKey(
        "tasks.Task",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="activity_logs"
    )

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="activity_logs"
    )

    action = models.CharField(
        max_length=30,
        choices=Action.choices
    )

    summary = models.CharField(max_length=255)

    metadata = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.action} - {self.organization}"