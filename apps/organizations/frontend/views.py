from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction, IntegrityError
from django.db.models import Count
from django.shortcuts import redirect, get_object_or_404
from django.urls import reverse
from django.views.generic import (
    ListView,
    CreateView,
    DetailView,
    FormView,
    View,
)
from django.core.exceptions import PermissionDenied

from apps.organizations.models import (
    Organization,
    OrganizationMembership,
)

from .forms import (
    OrganizationForm,
    AddOrganizationMemberForm,
    OrganizationMemberRoleForm,
)


# =========================================================
# ORGANIZATION LIST
# =========================================================

class OrganizationListView(LoginRequiredMixin, ListView):

    model = Organization
    template_name = "organizations/organization_list.html"
    context_object_name = "memberships"

    def get_queryset(self):

        return (
            OrganizationMembership.objects
            .filter(user=self.request.user)
            .select_related("organization")
            .annotate(
                member_count=Count("organization__memberships")
            )
            .order_by("-organization__created_at")
        )


# =========================================================
# ORGANIZATION CREATE
# =========================================================

class OrganizationCreateView(LoginRequiredMixin, CreateView):

    form_class = OrganizationForm
    template_name = "organizations/organization_form.html"

    @transaction.atomic
    def form_valid(self, form):

        organization = form.save(commit=False)

        organization.created_by = self.request.user
        organization.save()

        OrganizationMembership.objects.create(
            organization=organization,
            user=self.request.user,
            role=OrganizationMembership.Role.OWNER,
        )

        self.object = organization

        messages.success(
            self.request,
            f"{organization.name} was created successfully."
        )

        return redirect(
            "organizations_frontend:organization-detail",
            pk=organization.pk
        )


# =========================================================
# ORGANIZATION DETAIL
# =========================================================

class OrganizationDetailView(LoginRequiredMixin, DetailView):

    model = Organization
    template_name = "organizations/organization_detail.html"
    context_object_name = "organization"

    def get_queryset(self):

        return (
            Organization.objects
            .filter(memberships__user=self.request.user)
            .annotate(
                member_count=Count("memberships")
            )
        )

    def get_context_data(self, **kwargs):

        context = super().get_context_data(**kwargs)

        current_membership = OrganizationMembership.objects.get(
            organization=self.object,
            user=self.request.user
        )

        memberships = list(
            OrganizationMembership.objects
            .filter(organization=self.object)
            .select_related("user")
            .order_by("joined_at")
        )

        can_manage_members = current_membership.role in [
            OrganizationMembership.Role.OWNER,
            OrganizationMembership.Role.ADMIN,
        ]

        # Decide which member-management actions the
        # current user is allowed to perform.
        for membership in memberships:

            membership.can_manage = (
                can_manage_members
                and membership.role != OrganizationMembership.Role.OWNER
                and membership.user_id != self.request.user.id
                and (
                    current_membership.role
                    == OrganizationMembership.Role.OWNER
                    or membership.role
                    == OrganizationMembership.Role.MEMBER
                )
            )

        context["memberships"] = memberships

        context["current_membership"] = current_membership

        context["can_manage_members"] = can_manage_members

        return context


# =========================================================
# COMMON ORGANIZATION MEMBERSHIP MANAGEMENT
# =========================================================

class OrganizationMemberManagementMixin(LoginRequiredMixin):
    
    def dispatch(self, request, *args, **kwargs):

        if not request.user.is_authenticated:
            return self.handle_no_permission()

        # Only find organizations that the current user belongs to.
        self.organization = get_object_or_404(
            Organization.objects.filter(
                memberships__user=request.user
            ),
            pk=kwargs["pk"]
        )

        self.requester_membership = get_object_or_404(
            OrganizationMembership,
            organization=self.organization,
            user=request.user
        )

        # Only Owners and Admins can manage organization members.
        if self.requester_membership.role not in [
            OrganizationMembership.Role.OWNER,
            OrganizationMembership.Role.ADMIN,
        ]:
            raise PermissionDenied(
                "You don't have permission to manage organization members."
            )

        # Load and authorize the target membership when
        # the URL contains membership_id.
        if "membership_id" in kwargs:

            self.membership = get_object_or_404(
                OrganizationMembership.objects.select_related("user"),
                pk=kwargs["membership_id"],
                organization=self.organization
            )

            # The Owner's membership cannot be changed or removed.
            if self.membership.role == OrganizationMembership.Role.OWNER:
                raise PermissionDenied(
                    "The organization owner's membership cannot be modified."
                )

            # Users cannot modify themselves through this interface.
            if self.membership.user_id == request.user.id:
                raise PermissionDenied(
                    "You cannot modify or remove your own membership."
                )

            # Admins cannot modify other Admins.
            if (
                self.requester_membership.role
                == OrganizationMembership.Role.ADMIN
                and self.membership.role
                == OrganizationMembership.Role.ADMIN
            ):
                raise PermissionDenied(
                    "Admins cannot modify other admins."
                )

        return super().dispatch(request, *args, **kwargs)

    def get_success_url(self):

        return reverse(
            "organizations_frontend:organization-detail",
            kwargs={"pk": self.organization.pk}
        )


# =========================================================
# ADD ORGANIZATION MEMBER
# =========================================================

class OrganizationMemberAddView(
    OrganizationMemberManagementMixin,
    FormView
):

    form_class = AddOrganizationMemberForm

    template_name = "organizations/add_member.html"

    def get_form_kwargs(self):

        kwargs = super().get_form_kwargs()

        kwargs["organization"] = self.organization

        kwargs["allow_admin"] = (
            self.requester_membership.role
            == OrganizationMembership.Role.OWNER
        )

        return kwargs

    def form_valid(self, form):

        try:

            with transaction.atomic():

                OrganizationMembership.objects.create(
                    organization=self.organization,
                    user=form.user,
                    role=form.cleaned_data["role"],
                )

        except IntegrityError:

            form.add_error(
                "email",
                "This user is already a member of the organization."
            )

            return self.form_invalid(form)

        messages.success(
            self.request,
            f"{form.user.email} was added to {self.organization.name}."
        )

        return redirect(self.get_success_url())

    def get_context_data(self, **kwargs):

        context = super().get_context_data(**kwargs)

        context["organization"] = self.organization

        return context


# =========================================================
# UPDATE ORGANIZATION MEMBER ROLE
# =========================================================

class OrganizationMemberUpdateView(
    OrganizationMemberManagementMixin,
    FormView
):

    form_class = OrganizationMemberRoleForm

    template_name = "organizations/update_member.html"

    def get_initial(self):

        initial = super().get_initial()

        initial["role"] = self.membership.role

        return initial

    def form_valid(self, form):

        self.membership.role = form.cleaned_data["role"]

        self.membership.save(update_fields=["role"])

        messages.success(
            self.request,
            f"{self.membership.user.email}'s role was updated."
        )

        return redirect(self.get_success_url())

    def get_context_data(self, **kwargs):

        context = super().get_context_data(**kwargs)

        context["organization"] = self.organization
        context["membership"] = self.membership

        return context


# =========================================================
# REMOVE ORGANIZATION MEMBER
# =========================================================

class OrganizationMemberRemoveView(
    OrganizationMemberManagementMixin,
    View
):

    def post(self, request, *args, **kwargs):

        email = self.membership.user.email

        self.membership.delete()

        messages.success(
            request,
            f"{email} was removed from {self.organization.name}."
        )

        return redirect(self.get_success_url())