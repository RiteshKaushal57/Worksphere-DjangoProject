from django.db import transaction
from django.shortcuts import get_object_or_404

from rest_framework.generics import CreateAPIView,UpdateAPIView, ListAPIView, RetrieveAPIView, DestroyAPIView
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from rest_framework import status
from rest_framework.response import Response
from apps.organizations.models import Organization, OrganizationMembership
from rest_framework.filters import SearchFilter, OrderingFilter
from django_filters.rest_framework import DjangoFilterBackend

from .models import Project, ProjectMembership
from .serializers import ProjectSerializer, ProjectListSerializer, ProjectDetailSerializer, ProjectMembershipSerializer, ProjectMembershipUpdateSerializer, ProjectUpdateSerializer
from apps.projects.pagination import ProjectPagination
from apps.collaboration.models import ActivityLog
from apps.collaboration.services import create_activity


class ProjectCreateView(CreateAPIView):

    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticated]

    def get_organization(self):

        if not hasattr(self, "_organization"):

            organization = get_object_or_404(
                Organization,
                pk=self.kwargs["org_id"]
            )

            if not OrganizationMembership.objects.filter(
                organization=organization,
                user=self.request.user,
                role__in=[
                    OrganizationMembership.Role.OWNER,
                    OrganizationMembership.Role.ADMIN
                ]
            ).exists():

                raise PermissionDenied(
                    "You don't have permission to create projects."
                )

            self._organization = organization

        return self._organization

    def get_serializer_context(self):

        context = super().get_serializer_context()

        context["organization"] = self.get_organization()

        return context

    @transaction.atomic
    def perform_create(self, serializer):

        organization = self.get_organization()

        project = serializer.save(
           organization=organization,
           created_by=self.request.user
     )

        ProjectMembership.objects.create(
            project=project,
            user=self.request.user,
            role=ProjectMembership.Role.MANAGER,
           added_by=self.request.user
         )

        create_activity(
            organization=organization,
            project=project,
            actor=self.request.user,
            action=ActivityLog.Action.PROJECT_CREATED,
            summary=f"Created project: {project.name}"
        )


class ProjectListView(ListAPIView):

    serializer_class = ProjectListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = ProjectPagination

    
    filter_backends = [SearchFilter, DjangoFilterBackend, OrderingFilter]
    search_fields = ["name", "project_key"]
    filterset_fields = ["status", "team"]
    ordering_fields = [
    "name",
    "project_key",
    "status",
    "start_date",
    "target_end_date",
    "created_at",
    "updated_at"
    ]

    ordering = ["-created_at"]


    def get_queryset(self):

        organization = get_object_or_404(
            Organization,
            pk=self.kwargs["org_id"]
    )

        organization_membership = OrganizationMembership.objects.filter(
            organization=organization,
            user=self.request.user
    ).first()

        if not organization_membership:
            raise PermissionDenied(
            "You are not a member of this organization."
        )

        is_org_owner_or_admin = organization_membership.role in [
            OrganizationMembership.Role.OWNER,
            OrganizationMembership.Role.ADMIN
    ]

        if is_org_owner_or_admin:
            return Project.objects.filter(
            organization=organization
        )

        return Project.objects.filter(
            organization=organization,
            memberships__user=self.request.user
    )


class ProjectDetailView(RetrieveAPIView):

    serializer_class = ProjectDetailSerializer
    permission_classes = [IsAuthenticated]

    lookup_field = "pk"
    lookup_url_kwarg = "project_id"

    def get_queryset(self):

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

        is_org_owner_or_admin = OrganizationMembership.objects.filter(
            organization=organization,
            user=self.request.user,
            role__in=[
                OrganizationMembership.Role.OWNER,
                OrganizationMembership.Role.ADMIN
            ]
        ).exists()

        is_project_member = ProjectMembership.objects.filter(
            project__organization=organization,
            user=self.request.user
        ).exists()

        if not (is_project_member or is_org_owner_or_admin):
            raise PermissionDenied(
                "You are not allowed to view this project."
            )

        if is_org_owner_or_admin:
            return Project.objects.filter(
                organization=organization
            )

        return Project.objects.filter(
            organization=organization,
            memberships__user=self.request.user
        )


class ProjectUpdateView(UpdateAPIView):

    serializer_class = ProjectUpdateSerializer
    permission_classes = [IsAuthenticated]

    lookup_field = "pk"
    lookup_url_kwarg = "project_id"

    def get_queryset(self):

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

        is_org_owner_or_admin = OrganizationMembership.objects.filter(
            organization=organization,
            user=self.request.user,
            role__in=[
                OrganizationMembership.Role.OWNER,
                OrganizationMembership.Role.ADMIN
            ]
        ).exists()

        is_project_manager = ProjectMembership.objects.filter(
            project__organization=organization,
            project_id=self.kwargs["project_id"],
            user=self.request.user,
            role=ProjectMembership.Role.MANAGER
        ).exists()

        if not (is_org_owner_or_admin or is_project_manager):
            raise PermissionDenied(
                "You are not allowed to update this project."
            )

        if is_org_owner_or_admin:
            return Project.objects.filter(
                organization=organization
            )

        return Project.objects.filter(
            organization=organization,
            memberships__user=self.request.user,
            memberships__role=ProjectMembership.Role.MANAGER
        )


class ProjectArchiveView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, org_id, project_id):

        organization = get_object_or_404(
            Organization,
            pk=org_id
        )

        is_org_member = OrganizationMembership.objects.filter(
            organization=organization,
            user=request.user
        ).exists()

        if not is_org_member:
            raise PermissionDenied(
                "You are not a member of this organization."
            )

        project = get_object_or_404(
            Project,
            pk=project_id,
            organization=organization
        )

        is_org_owner_or_admin = OrganizationMembership.objects.filter(
            organization=organization,
            user=request.user,
            role__in=[
                OrganizationMembership.Role.OWNER,
                OrganizationMembership.Role.ADMIN
            ]
        ).exists()

        is_project_manager = ProjectMembership.objects.filter(
            project=project,
            user=request.user,
            role=ProjectMembership.Role.MANAGER
        ).exists()

        if not (is_org_owner_or_admin or is_project_manager):
            raise PermissionDenied(
                "You are not allowed to archive this project."
            )

        old_status = project.status

        if old_status != Project.Status.ARCHIVED:

            with transaction.atomic():

                project.status = Project.Status.ARCHIVED

                project.save(
                    update_fields=["status", "updated_at"]
                )

                create_activity(
                    organization=organization,
                    project=project,
                    actor=request.user,
                    action=ActivityLog.Action.PROJECT_STATUS_CHANGED,
                    summary=f"Changed project status from {old_status} to {project.status}",
                    metadata={
                        "old_status": old_status,
                        "new_status": project.status
                    }
                )

        return Response(
            {"message": "Project archived successfully."},
            status=status.HTTP_200_OK
        )


class AddProjectMemberView(CreateAPIView):

    serializer_class = ProjectMembershipSerializer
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

        is_project_manager = ProjectMembership.objects.filter(
            project=project,
            user=self.request.user,
            role=ProjectMembership.Role.MANAGER
        ).exists()

        if not (is_org_owner_or_admin or is_project_manager):
            raise PermissionDenied(
                "You are not allowed to add members to this project."
            )

        return project

    def get_serializer_context(self):

        context = super().get_serializer_context()
        project = self.get_project()
        context["project"] = project
        return context

    @transaction.atomic
    def perform_create(self, serializer):

        project = self.get_project()

        membership = serializer.save(
            project=project,
            added_by=self.request.user
        )

        create_activity(
            organization=project.organization,
            project=project,
            actor=self.request.user,
            action=ActivityLog.Action.MEMBER_ADDED,
            summary=f"Added {membership.user} to project {project.name}",
            metadata={
                "member_user_id": membership.user_id,
                "role": membership.role
            }
    )


class ListProjectMemberView(ListAPIView):

    serializer_class = ProjectMembershipSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):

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
                "You are not allowed to view this project's members."
            )

        return ProjectMembership.objects.filter(
            project=project
        )



class UpdateProjectMemberView(UpdateAPIView):

    serializer_class = ProjectMembershipUpdateSerializer
    permission_classes = [IsAuthenticated]

    lookup_field = "pk"
    lookup_url_kwarg = "membership_id"

    def get_queryset(self):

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


        is_project_manager = ProjectMembership.objects.filter(
            project=project,
            user=self.request.user,
            role=ProjectMembership.Role.MANAGER
        ).exists()

        if not (is_org_owner_or_admin or is_project_manager):
            raise PermissionDenied(
                "You are not allowed to update project members."
            )

        return ProjectMembership.objects.filter(
            project=project
        )



class RemoveProjectMemberView(DestroyAPIView):

    permission_classes = [IsAuthenticated]

    lookup_field = "pk"
    lookup_url_kwarg = "membership_id"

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

        # Check project Manager permissions
        is_project_manager = ProjectMembership.objects.filter(
            project=project,
            user=self.request.user,
            role=ProjectMembership.Role.MANAGER
        ).exists()

        if not (is_org_owner_or_admin or is_project_manager):
            raise PermissionDenied(
                "You are not allowed to remove project members."
            )

        # Restrict deletion to memberships of this particular project
        return ProjectMembership.objects.filter(
            project=project
        )



    