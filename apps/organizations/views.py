from django.db import transaction
from django.shortcuts import get_object_or_404

from rest_framework.generics import (
    CreateAPIView,
    ListAPIView,
    RetrieveAPIView,
    UpdateAPIView,
    DestroyAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied

from .models import Organization, OrganizationMembership

from .serializers import (
    OrganizationSerializer,
    AddOrganizationMemberSerializer,
    OrganizationMembershipListSerializer,
    UpdateOrganizationMemberSerializer,
)

from .permissions import (
    IsOrganizationOwnerOrAdmin,
    IsOrganizationOwner,
)



class OrganizationCreateView(CreateAPIView):

    queryset = Organization.objects.all()
    serializer_class = OrganizationSerializer
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def perform_create(self, serializer):

        organization = serializer.save(created_by=self.request.user)

        OrganizationMembership.objects.create(
            user=self.request.user,
            organization=organization,
            role=OrganizationMembership.Role.OWNER
        )



class OrganizationListView(ListAPIView):

    serializer_class = OrganizationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Organization.objects.filter(
            memberships__user=self.request.user
        )


class OrganizationDetailView(RetrieveAPIView):

    serializer_class = OrganizationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):

        return Organization.objects.filter(
            memberships__user=self.request.user
        )


class OrganizationUpdateView(UpdateAPIView):

    serializer_class = OrganizationSerializer
    permission_classes = [
        IsAuthenticated,
        IsOrganizationOwnerOrAdmin
    ]

    def get_queryset(self):

        return Organization.objects.filter(
            memberships__user=self.request.user
        )


class OrganizationDeleteView(DestroyAPIView):

    serializer_class = OrganizationSerializer
    permission_classes = [
        IsAuthenticated,
        IsOrganizationOwner
    ]

    def get_queryset(self):

        return Organization.objects.filter(
            memberships__user=self.request.user
        )



class AddOrganizationMemberView(CreateAPIView):

    serializer_class = AddOrganizationMemberSerializer
    permission_classes = [IsAuthenticated]

    def get_organization(self):

        organization = get_object_or_404(
            Organization,
            pk=self.kwargs["pk"]
        )

        membership = OrganizationMembership.objects.filter(
            organization=organization,
            user=self.request.user
        ).first()

        if not membership or membership.role not in [
            OrganizationMembership.Role.OWNER,
            OrganizationMembership.Role.ADMIN
        ]:
            raise PermissionDenied(
                "You don't have permission to add members."
            )

        return organization

    def get_serializer_context(self):

        context = super().get_serializer_context()
        context["organization"] = self.get_organization()

        return context

    def perform_create(self, serializer):

        organization = self.get_organization()

        requester_membership = OrganizationMembership.objects.get(
            organization=organization,
            user=self.request.user
        )

        requested_role = serializer.validated_data["role"]

        if (
            requester_membership.role == OrganizationMembership.Role.ADMIN
            and requested_role == OrganizationMembership.Role.ADMIN
        ):
            raise PermissionDenied(
                "Admins cannot add other admins."
            )

        serializer.save(organization=organization)


class OrganizationMemberListView(ListAPIView):

    serializer_class = OrganizationMembershipListSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):

        organization = get_object_or_404(
            Organization.objects.filter(
                memberships__user=self.request.user
            ),
            pk=self.kwargs["pk"]
        )

        return OrganizationMembership.objects.filter(
            organization=organization
        ).select_related("user")


class OrganizationMemberDetailView(RetrieveUpdateDestroyAPIView):

    serializer_class = UpdateOrganizationMemberSerializer
    permission_classes = [IsAuthenticated]

    lookup_url_kwarg = "membership_id"

    def get_queryset(self):

        return OrganizationMembership.objects.filter(
            organization_id=self.kwargs["pk"],
            organization__memberships__user=self.request.user
        ).select_related("organization", "user")

    def get_object(self):

        membership = super().get_object() # Person whose membership record we wants to change

        requester_membership = OrganizationMembership.objects.filter(
            organization=membership.organization,
            user=self.request.user
        ).first()

        if not requester_membership:
            raise PermissionDenied(
                "You are not a member of this organization."
            )

        # GET requests are allowed for all organization members.
        # The following restrictions apply to modification requests.

        if self.request.method in ["PUT", "PATCH", "DELETE"]:

            # The organization owner's membership cannot be modified.
            if membership.role == OrganizationMembership.Role.OWNER:
                raise PermissionDenied(
                    "The organization owner's role cannot be changed or removed."
                )

            # Users cannot modify or remove their own membership.
            if membership.user == self.request.user:
                raise PermissionDenied(
                    "You cannot modify or remove yourself through this endpoint."
                )

            # Ordinary members cannot modify other memberships.
            if requester_membership.role == OrganizationMembership.Role.MEMBER:
                raise PermissionDenied(
                    "You don't have permission to modify members."
                )

            # Admins cannot modify other admins.
            if (
                requester_membership.role == OrganizationMembership.Role.ADMIN
                and membership.role == OrganizationMembership.Role.ADMIN
            ):
                raise PermissionDenied(
                    "Admins cannot modify other admins."
                )

        return membership