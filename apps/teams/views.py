from django.db import transaction
from django.shortcuts import get_object_or_404

from rest_framework.exceptions import PermissionDenied
from rest_framework.generics import (
    CreateAPIView,
    ListAPIView,
    RetrieveUpdateDestroyAPIView,
    UpdateAPIView,
    DestroyAPIView
)
from rest_framework.permissions import IsAuthenticated

from apps.organizations.models import OrganizationMembership, Organization

from .models import Team, TeamMembership

from .serializers import (
    TeamSerializer,
    AddTeamMemberSerializer,
    ListTeamMemberSerializer,
    UpdateTeamMemberSerializer
)




class TeamCreateView(CreateAPIView):

    serializer_class = TeamSerializer
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def perform_create(self, serializer):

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
                "You don't have permission to create teams."
            )

        team = serializer.save(
            created_by=self.request.user,
            organization=organization
        )

        TeamMembership.objects.create(
            team=team,
            user=self.request.user,
            role=TeamMembership.Role.TEAM_LEAD
        )




class TeamListView(ListAPIView):

    serializer_class = TeamSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):

        organization = get_object_or_404(
            Organization,
            pk=self.kwargs["org_id"]
        )

        if not OrganizationMembership.objects.filter(
            organization=organization,
            user=self.request.user
        ).exists():

            raise PermissionDenied(
                "You are not authorized to view this organization's teams."
            )

        return Team.objects.filter(
            organization=organization
        )




class TeamDetailView(RetrieveUpdateDestroyAPIView):

    serializer_class = TeamSerializer
    permission_classes = [IsAuthenticated]

    lookup_field = "pk"
    lookup_url_kwarg = "team_id"

    def get_queryset(self):

        organization = get_object_or_404(
            Organization,
            pk=self.kwargs["org_id"]
        )

        membership = OrganizationMembership.objects.filter(
            organization=organization,
            user=self.request.user
        ).first()

        if not membership:
            raise PermissionDenied(
                "You are not a member of this organization."
            )

        if self.request.method in ["PUT", "PATCH", "DELETE"]:

            if membership.role not in [
                OrganizationMembership.Role.OWNER,
                OrganizationMembership.Role.ADMIN
            ]:

                raise PermissionDenied(
                    "You don't have permission to modify this team."
                )

        return Team.objects.filter(
            organization=organization
        )



class AddTeamMemberView(CreateAPIView):

    serializer_class = AddTeamMemberSerializer
    permission_classes = [IsAuthenticated]

    def get_team(self):

        organization = get_object_or_404(
            Organization,
            pk=self.kwargs["org_id"]
        )

        team = get_object_or_404(
            Team,
            pk=self.kwargs["team_id"],
            organization=organization
        )

        requester_membership = OrganizationMembership.objects.filter(
            organization=organization,
            user=self.request.user
        ).first()

        if not requester_membership:

            raise PermissionDenied(
                "You are not a member of this organization."
            )

        is_org_admin = requester_membership.role in [
            OrganizationMembership.Role.OWNER,
            OrganizationMembership.Role.ADMIN
        ]

        is_team_lead = TeamMembership.objects.filter(
            team=team,
            user=self.request.user,
            role=TeamMembership.Role.TEAM_LEAD
        ).exists()

        if not (is_org_admin or is_team_lead):

            raise PermissionDenied(
                "You are not authorized to manage this team's members."
            )

        return team

    def get_serializer_context(self):

        context = super().get_serializer_context()

        context["team"] = self.get_team()

        return context



class ListTeamMemberView(ListAPIView):

    serializer_class = ListTeamMemberSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):

        organization = get_object_or_404(
            Organization,
            pk=self.kwargs["org_id"]
        )

        team = get_object_or_404(
            Team,
            pk=self.kwargs["team_id"],
            organization=organization
        )

        if not OrganizationMembership.objects.filter(
            organization=organization,
            user=self.request.user
        ).exists():

            raise PermissionDenied(
                "You are not authorized to view team members."
            )

        return TeamMembership.objects.filter(
            team=team,
            user__organization_memberships__organization=organization
        ).select_related("user")




class UpdateTeamMemberView(UpdateAPIView):

    serializer_class = UpdateTeamMemberSerializer
    permission_classes = [IsAuthenticated]

    lookup_field = "pk"
    lookup_url_kwarg = "membership_id"

    def get_queryset(self):

        organization = get_object_or_404(
            Organization,
            pk=self.kwargs["org_id"]
        )

        team = get_object_or_404(
            Team,
            pk=self.kwargs["team_id"],
            organization=organization
        )

        requester_membership = OrganizationMembership.objects.filter(
            organization=organization,
            user=self.request.user
        ).first()

        if not requester_membership:

            raise PermissionDenied(
                "You are not a member of this organization."
            )

        is_org_admin = requester_membership.role in [
            OrganizationMembership.Role.OWNER,
            OrganizationMembership.Role.ADMIN
        ]

        is_team_lead = TeamMembership.objects.filter(
            team=team,
            user=self.request.user,
            role=TeamMembership.Role.TEAM_LEAD
        ).exists()

        if not (is_org_admin or is_team_lead):

            raise PermissionDenied(
                "You are not authorized to update team members."
            )

        return TeamMembership.objects.filter(
            team=team,
            user__organization_memberships__organization=organization
        ).select_related("user", "team")

    def get_object(self):

        membership = super().get_object()

        if membership.user_id == self.request.user.id:

            raise PermissionDenied(
                "You cannot modify your own team membership."
            )

        return membership



class DeleteTeamMemberView(DestroyAPIView):

    permission_classes = [IsAuthenticated]

    lookup_field = "pk"
    lookup_url_kwarg = "membership_id"

    def get_queryset(self):

        organization = get_object_or_404(
            Organization,
            pk=self.kwargs["org_id"]
        )

        team = get_object_or_404(
            Team,
            pk=self.kwargs["team_id"],
            organization=organization
        )

        requester_membership = OrganizationMembership.objects.filter(
            organization=organization,
            user=self.request.user
        ).first()

        if not requester_membership:

            raise PermissionDenied(
                "You are not a member of this organization."
            )

        is_org_admin = requester_membership.role in [
            OrganizationMembership.Role.OWNER,
            OrganizationMembership.Role.ADMIN
        ]

        is_team_lead = TeamMembership.objects.filter(
            team=team,
            user=self.request.user,
            role=TeamMembership.Role.TEAM_LEAD
        ).exists()

        if not (is_org_admin or is_team_lead):

            raise PermissionDenied(
                "You are not authorized to remove team members."
            )

        return TeamMembership.objects.filter(
            team=team,
            user__organization_memberships__organization=organization
        ).select_related("user", "team")

    def get_object(self):

        membership = super().get_object()

        if membership.user_id == self.request.user.id:

            raise PermissionDenied(
                "You cannot remove your own team membership."
            )

        return membership