from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.tasks.models import Task
from apps.projects.models import ProjectMembership
from apps.organizations.models import OrganizationMembership


from apps.collaboration.serializers import CommentSerializer, AttachmentSerializer, ActivityLogSerializer

User = get_user_model()


class TaskCreateSerializer(serializers.ModelSerializer):

    assignee_id = serializers.PrimaryKeyRelatedField(
        source="assignee",
        queryset=User.objects.all(),
        required=False,
        allow_null=True
    )

    def validate_assignee_id(self, value):

        if value is None:
            return value

        project = self.context["project"]

        is_org_member = OrganizationMembership.objects.filter(
            organization=project.organization,
            user=value
        ).exists()

        is_project_member = ProjectMembership.objects.filter(
            project=project,
            user=value
        ).exists()

        if not (is_org_member and is_project_member):
            raise serializers.ValidationError(
            "The selected user is not an active member of this project."
        )

        return value

    class Meta:
        model = Task

        fields = [
            "id",
            "project",
            "title",
            "description",
            "status",
            "priority",
            "reporter",
            "assignee_id",
            "due_date",
            "created_at",
            "updated_at",
            "completed_at"
        ]

        read_only_fields = [
            "id",
            "project",
            "status",
            "reporter",
            "created_at",
            "updated_at",
            "completed_at"
        ]


class TaskListSerializer(serializers.ModelSerializer):

    class Meta:
        model = Task

        fields = [
            "id",
            "title",
            "description",
            "status",
            "priority",
            "reporter",
            "assignee",
            "due_date",
            "created_at",
            "updated_at",
            "completed_at"
        ]

        read_only_fields = fields


class TaskDetailSerializer(serializers.ModelSerializer):

    comments = CommentSerializer(many=True, read_only=True)

    attachments = AttachmentSerializer(many=True, read_only=True)

    activity = ActivityLogSerializer(
        source="activity_logs",
        many=True,
        read_only=True
    )

    class Meta:
        model = Task

        fields = [
            "id",
            "project",
            "title",
            "description",
            "status",
            "priority",
            "reporter",
            "assignee",
            "due_date",
            "created_at",
            "updated_at",
            "completed_at",
            "comments",
            "attachments",
            "activity"
        ]

        read_only_fields = fields


class TaskUpdateSerializer(serializers.ModelSerializer):

    assignee_id = serializers.PrimaryKeyRelatedField(
        source="assignee",
        queryset=User.objects.filter(is_active=True),
        required=False,
        allow_null=True
    )

    def validate_assignee_id(self, value):

        if not self.context["can_assign_tasks"]:
            raise serializers.ValidationError(
                "You are not allowed to reassign tasks."
            )

        if value is None:
            return value

        project = self.context["project"]

        is_org_member = OrganizationMembership.objects.filter(
            organization=project.organization,
            user=value
        ).exists()

        is_project_member = ProjectMembership.objects.filter(
            project=project,
            user=value
        ).exists()

        if not (is_org_member and is_project_member):
            raise serializers.ValidationError(
                "The selected user is not an active member of this project."
            )

        return value

    class Meta:
        model = Task

        fields = [
            "id",
            "project",
            "title",
            "description",
            "status",
            "priority",
            "reporter",
            "assignee_id",
            "due_date",
            "created_at",
            "updated_at",
            "completed_at"
        ]

        read_only_fields = [
            "id",
            "project",
            "status",
            "reporter",
            "created_at",
            "updated_at",
            "completed_at"
        ]


class TaskTransitionSerializer(serializers.Serializer):

    to_status = serializers.ChoiceField(
        choices=Task.Status.choices
    )


class MyTaskListSerializer(serializers.ModelSerializer):

    project_name = serializers.CharField(
        source="project.name",
        read_only=True
    )

    project_key = serializers.CharField(
        source="project.project_key",
        read_only=True
    )

    class Meta:
        model = Task

        fields = [
            "id",
            "project",
            "project_name",
            "project_key",
            "title",
            "description",
            "status",
            "priority",
            "reporter",
            "assignee",
            "due_date",
            "created_at",
            "updated_at",
            "completed_at"
        ]

        read_only_fields = fields

