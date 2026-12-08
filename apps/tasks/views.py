from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db import transaction
from django.db.models import Prefetch


from rest_framework.generics import CreateAPIView, ListAPIView, RetrieveAPIView, UpdateAPIView, DestroyAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.filters import SearchFilter

from django_filters.rest_framework import DjangoFilterBackend
from apps.tasks.filters import TaskFilter

from apps.collaboration.models import Comment, Attachment, ActivityLog
from apps.collaboration.services import create_activity
from apps.collaboration.models import ActivityLog
from apps.organizations.models import Organization, OrganizationMembership
from apps.projects.models import Project, ProjectMembership
from apps.tasks.serializers import TaskCreateSerializer, TaskListSerializer, TaskDetailSerializer, TaskUpdateSerializer, TaskTransitionSerializer, MyTaskListSerializer
from apps.tasks.models import Task
from apps.tasks.pagination import TaskPagination



class TaskCreateView(CreateAPIView):

    serializer_class = TaskCreateSerializer
    permission_classes = [IsAuthenticated]

    def get_project(self):

        organization = get_object_or_404(
            Organization,
            pk=self.kwargs["org_id"]
        )

        is_org_member = OrganizationMembership.objects.filter(
            organization=organization,
            user=self.request.user
        ).exists()

        if not is_org_member:
            raise PermissionDenied(
                "You are not a member of this organization."
            )

        project = get_object_or_404(
            Project,
            pk=self.kwargs["project_id"],
            organization=organization
        )

        is_org_owner_or_admin = OrganizationMembership.objects.filter(
            organization=organization,
            user=self.request.user,
            role__in=[
                OrganizationMembership.Role.OWNER,
                OrganizationMembership.Role.ADMIN
            ]
        ).exists()

        is_project_member = ProjectMembership.objects.filter(
            project=project,
            user=self.request.user
        ).exists()

        if not (is_org_owner_or_admin or is_project_member):
            raise PermissionDenied(
                "You are not allowed to create tasks in this project."
            )

        if project.status == Project.Status.ARCHIVED:
            raise PermissionDenied(
                "Tasks cannot be created in an archived project."
            )

        return project

    def get_serializer_context(self):

        context = super().get_serializer_context()

        context["project"] = self.get_project()

        return context

    def perform_create(self, serializer):

        project = self.get_project()

        task = serializer.save(
        project=project,
        reporter=self.request.user
        )

        create_activity(
        organization=project.organization,
        project=project,
        task=task,
        actor=self.request.user,
        action=ActivityLog.Action.TASK_CREATED,
        summary=f"Created task: {task.title}"
        )


class TaskListView(ListAPIView):

    serializer_class = TaskListSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [SearchFilter]
    filter_backends = [SearchFilter,DjangoFilterBackend]
    search_fields = ["title","description"]
    filterset_class = TaskFilter
    ordering_fields = [
    "title",
    "status",
    "priority",
    "due_date",
    "created_at",
    "updated_at"
    ]

    ordering = ["-created_at"]
    pagination_class = TaskPagination

    def get_queryset(self):

        organization = get_object_or_404(
            Organization,
            pk=self.kwargs["org_id"]
        )

        # Check organization membership
        is_org_member = OrganizationMembership.objects.filter(
            organization=organization,
            user=self.request.user
        ).exists()

        if not is_org_member:
            raise PermissionDenied(
                "You are not a member of this organization."
            )

        # Retrieve project belonging to this organization
        project = get_object_or_404(
            Project,
            pk=self.kwargs["project_id"],
            organization=organization
        )

        # Check organization Owner/Admin permissions
        is_org_owner_or_admin = OrganizationMembership.objects.filter(
            organization=organization,
            user=self.request.user,
            role__in=[
                OrganizationMembership.Role.OWNER,
                OrganizationMembership.Role.ADMIN
            ]
        ).exists()

        # Check project membership
        is_project_member = ProjectMembership.objects.filter(
            project=project,
            user=self.request.user
        ).exists()

        if not (is_org_owner_or_admin or is_project_member):
            raise PermissionDenied(
                "You are not allowed to view tasks in this project."
            )

        return Task.objects.filter(
            project=project
        ).select_related(
            "reporter",
            "assignee"
        ).order_by("-created_at")


class TaskDetailView(RetrieveAPIView):

    serializer_class = TaskDetailSerializer
    permission_classes = [IsAuthenticated]

    lookup_field = "pk"
    lookup_url_kwarg = "task_id"

    def get_queryset(self):

        organization = get_object_or_404(
            Organization,
            pk=self.kwargs["org_id"]
        )

        # Check organization membership
        is_org_member = OrganizationMembership.objects.filter(
            organization=organization,
            user=self.request.user
        ).exists()

        if not is_org_member:
            raise PermissionDenied(
                "You are not a member of this organization."
            )

        # Retrieve project belonging to this organization
        project = get_object_or_404(
            Project,
            pk=self.kwargs["project_id"],
            organization=organization
        )

        # Check organization Owner/Admin permissions
        is_org_owner_or_admin = OrganizationMembership.objects.filter(
            organization=organization,
            user=self.request.user,
            role__in=[
                OrganizationMembership.Role.OWNER,
                OrganizationMembership.Role.ADMIN
            ]
        ).exists()

        # Check project membership
        is_project_member = ProjectMembership.objects.filter(
            project=project,
            user=self.request.user
        ).exists()

        if not (is_org_owner_or_admin or is_project_member):
            raise PermissionDenied(
                "You are not allowed to view tasks in this project."
            )

        return Task.objects.filter(
            project=project
        ).select_related(
            "project",
            "reporter",
            "assignee"
        ).prefetch_related(
            Prefetch(
                "comments",
                queryset=Comment.objects.select_related("author")
        ),
            Prefetch(
                "attachments",
                queryset=Attachment.objects.select_related("uploaded_by")
        ),
            Prefetch(
                "activity_logs",
                queryset=ActivityLog.objects.select_related("actor").order_by("-created_at")
        )
    )


class TaskUpdateView(UpdateAPIView):

    serializer_class = TaskUpdateSerializer
    permission_classes = [IsAuthenticated]

    lookup_field = "pk"
    lookup_url_kwarg = "task_id"

    def get_project(self):

        organization = get_object_or_404(
            Organization,
            pk=self.kwargs["org_id"]
        )

        is_org_member = OrganizationMembership.objects.filter(
            organization=organization,
            user=self.request.user
        ).exists()

        if not is_org_member:
            raise PermissionDenied(
                "You are not a member of this organization."
            )

        project = get_object_or_404(
            Project,
            pk=self.kwargs["project_id"],
            organization=organization
        )

        if project.status == Project.Status.ARCHIVED:
            raise PermissionDenied(
                "Tasks in archived projects cannot be updated."
            )

        return project

    def get_queryset(self):

        project = self.get_project()

        is_org_owner_or_admin = OrganizationMembership.objects.filter(
            organization=project.organization,
            user=self.request.user,
            role__in=[
                OrganizationMembership.Role.OWNER,
                OrganizationMembership.Role.ADMIN
            ]
        ).exists()

        is_project_manager = ProjectMembership.objects.filter(
            project=project,
            user=self.request.user,
            role=ProjectMembership.Role.MANAGER
        ).exists()

        # Organization Owner/Admin and Project Manager
        # can update any task in this project.
        if is_org_owner_or_admin or is_project_manager:

            return Task.objects.filter(
                project=project
            )

        # Regular project members can update
        # only tasks assigned to themselves.
        is_project_member = ProjectMembership.objects.filter(
            project=project,
            user=self.request.user
        ).exists()

        if is_project_member:

            return Task.objects.filter(
                project=project,
                assignee=self.request.user
            )

        raise PermissionDenied(
            "You are not allowed to update tasks in this project."
        )

    def get_serializer_context(self):

        context = super().get_serializer_context()

        project = self.get_project()

        is_org_owner_or_admin = OrganizationMembership.objects.filter(
            organization=project.organization,
            user=self.request.user,
            role__in=[
                OrganizationMembership.Role.OWNER,
                OrganizationMembership.Role.ADMIN
            ]
        ).exists()

        is_project_manager = ProjectMembership.objects.filter(
            project=project,
            user=self.request.user,
            role=ProjectMembership.Role.MANAGER
        ).exists()

        context["project"] = project

        context["can_assign_tasks"] = (
            is_org_owner_or_admin or is_project_manager
        )

        return context

    def perform_update(self, serializer):

        task = self.get_object()

        old_assignee_id = task.assignee_id
        old_due_date = task.due_date

        with transaction.atomic():

            task = serializer.save()

        # Record task reassignment
            if old_assignee_id != task.assignee_id:

                create_activity(
                organization=task.project.organization,
                project=task.project,
                task=task,
                actor=self.request.user,
                action=ActivityLog.Action.TASK_ASSIGNED,
                summary="Task assignee changed.",
                metadata={
                    "old_assignee_id": old_assignee_id,
                    "new_assignee_id": task.assignee_id
                }
            )

        # Record due date change
            if old_due_date != task.due_date:

                create_activity(
                organization=task.project.organization,
                project=task.project,
                task=task,
                actor=self.request.user,
                action=ActivityLog.Action.DUE_DATE_CHANGED,
                summary="Task due date changed.",
                metadata={
                    "old_due_date": (
                        old_due_date.isoformat()
                        if old_due_date else None
                    ),
                    "new_due_date": (
                        task.due_date.isoformat()
                        if task.due_date else None
                    )
                }
            )


class TaskDeleteView(DestroyAPIView):

    permission_classes = [IsAuthenticated]

    lookup_field = "pk"
    lookup_url_kwarg = "task_id"

    def get_queryset(self):

        organization = get_object_or_404(
            Organization,
            pk=self.kwargs["org_id"]
        )

        # Check organization membership
        is_org_member = OrganizationMembership.objects.filter(
            organization=organization,
            user=self.request.user
        ).exists()

        if not is_org_member:
            raise PermissionDenied(
                "You are not a member of this organization."
            )

        # Retrieve project belonging to this organization
        project = get_object_or_404(
            Project,
            pk=self.kwargs["project_id"],
            organization=organization
        )

        if project.status == Project.Status.ARCHIVED:
            raise PermissionDenied(
                "Tasks in archived projects cannot be deleted."
            )

        # Check organization Owner/Admin permissions
        is_org_owner_or_admin = OrganizationMembership.objects.filter(
            organization=organization,
            user=self.request.user,
            role__in=[
                OrganizationMembership.Role.OWNER,
                OrganizationMembership.Role.ADMIN
            ]
        ).exists()

        # Check Project Manager permissions
        is_project_manager = ProjectMembership.objects.filter(
            project=project,
            user=self.request.user,
            role=ProjectMembership.Role.MANAGER
        ).exists()

        if not (is_org_owner_or_admin or is_project_manager):
            raise PermissionDenied(
                "You are not allowed to delete tasks in this project."
            )

        # Only return tasks belonging to this project
        return Task.objects.filter(
            project=project
        )    

    @transaction.atomic
    def perform_destroy(self, instance):

        task_title = instance.title
        project = instance.project
        organization = project.organization

        create_activity(
            organization=organization,
            project=project,
            actor=self.request.user,
            action=ActivityLog.Action.TASK_DELETED,
            summary=f"Deleted task: {task_title}",
            metadata={
                "task_id": instance.id,
                "task_title": task_title
            }
    )

        instance.delete()


class TaskTransitionView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, org_id, project_id, task_id):

        # Retrieve organization
        organization = get_object_or_404(
            Organization,
            pk=org_id
        )

        # Check organization membership
        is_org_member = OrganizationMembership.objects.filter(
            organization=organization,
            user=request.user
        ).exists()

        if not is_org_member:
            raise PermissionDenied(
                "You are not a member of this organization."
            )

        # Retrieve project
        project = get_object_or_404(
            Project,
            pk=project_id,
            organization=organization
        )

        if project.status == Project.Status.ARCHIVED:
            raise PermissionDenied(
                "Tasks in archived projects cannot be updated."
            )

        # Retrieve task belonging to this project
        task = get_object_or_404(
            Task,
            pk=task_id,
            project=project
        )

        # Check organization Owner/Admin permissions
        is_org_owner_or_admin = OrganizationMembership.objects.filter(
            organization=organization,
            user=request.user,
            role__in=[
                OrganizationMembership.Role.OWNER,
                OrganizationMembership.Role.ADMIN
            ]
        ).exists()

        # Check Project Manager permissions
        is_project_manager = ProjectMembership.objects.filter(
            project=project,
            user=request.user,
            role=ProjectMembership.Role.MANAGER
        ).exists()

        # Check project membership
        is_project_member = ProjectMembership.objects.filter(
            project=project,
            user=request.user
        ).exists()

        # Only authorized users can change task status
        is_assignee = (
            is_project_member
            and task.assignee_id == request.user.id
        )

        if not (
            is_org_owner_or_admin
            or is_project_manager
            or is_assignee
        ):
            raise PermissionDenied(
                "You are not allowed to change this task's status."
            )

        # Validate request data
        serializer = TaskTransitionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        new_status = serializer.validated_data["to_status"]

        # Define allowed transitions
        allowed_transitions = {

            Task.Status.TODO: [
                Task.Status.IN_PROGRESS,
                Task.Status.BLOCKED
            ],

            Task.Status.IN_PROGRESS: [
                Task.Status.IN_REVIEW,
                Task.Status.BLOCKED,
                Task.Status.DONE
            ],

            Task.Status.IN_REVIEW: [
                Task.Status.IN_PROGRESS,
                Task.Status.BLOCKED,
                Task.Status.DONE
            ],

            Task.Status.BLOCKED: [
                Task.Status.TODO,
                Task.Status.IN_PROGRESS
            ],

            Task.Status.DONE: [
                Task.Status.TODO,
                Task.Status.IN_PROGRESS
            ]
        }

        # Check whether requested transition is allowed
        if new_status not in allowed_transitions[task.status]:
            raise ValidationError({
                "to_status": (
                    f"Cannot transition from {task.status} "
                    f"to {new_status}."
                )
            })

        # Only Owner, Admin or Project Manager can reopen completed tasks
        if task.status == Task.Status.DONE:

            if not (is_org_owner_or_admin or is_project_manager):
                raise PermissionDenied(
                    "Only project managers and organization "
                    "administrators can reopen completed tasks."
                )

                # Update task and create activity log atomically
        old_status = task.status

        with transaction.atomic():

            task.status = new_status

            if new_status == Task.Status.DONE:
                task.completed_at = timezone.now()
            else:
                task.completed_at = None

            task.save(
                update_fields=[
                    "status",
                    "completed_at",
                    "updated_at"
                ]
            )

            create_activity(
                organization=organization,
                project=project,
                task=task,
                actor=request.user,
                action=ActivityLog.Action.TASK_STATUS_CHANGED,
                summary=(
                    f"Changed task status from {old_status} "
                    f"to {new_status}"
                ),
                metadata={
                    "old_status": old_status,
                    "new_status": new_status
                }
            )

        # Return updated task
        response_serializer = TaskDetailSerializer(task)

        return Response(
            {
                "message": "Task status updated successfully.",
                "task": response_serializer.data
            },
            status=status.HTTP_200_OK
        )


class MyTasksView(ListAPIView):

    serializer_class = MyTaskListSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [SearchFilter]
    filter_backends = [SearchFilter,DjangoFilterBackend]
    search_fields = ["title","description"]
    filterset_class = TaskFilter
    ordering_fields = [
    "title",
    "status",
    "priority",
    "due_date",
    "created_at",
    "updated_at"
    ]

    ordering = ["-created_at"]
    pagination_class = TaskPagination

    
    def get_queryset(self):

        user = self.request.user

        # Get organizations where the user is a member
        organization_ids = OrganizationMembership.objects.filter(
            user=user
        ).values("organization_id")

        # Get projects where the user has explicit membership
        project_ids = ProjectMembership.objects.filter(
            user=user
        ).values("project_id")

        # Return tasks assigned to the logged-in user
        return Task.objects.filter(
            assignee=user,
            project_id__in=project_ids,
            project__organization_id__in=organization_ids
        ).select_related(
            "project",
            "reporter",
            "assignee"
        ).order_by("-created_at")







