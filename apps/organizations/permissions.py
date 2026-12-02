from rest_framework.permissions import BasePermission


class IsOrganizationOwnerOrAdmin(BasePermission):

    def has_object_permission(self, request, view, obj):

        return obj.memberships.filter(
            user=request.user,
            role__in=[
                "OWNER",
                "ADMIN",
            ]
        ).exists()


class IsOrganizationOwner(BasePermission):

    def has_object_permission(self, request, view, obj):

        return obj.memberships.filter(
            user=request.user,
            role__in=[
                "OWNER"
            ]
        ).exists()