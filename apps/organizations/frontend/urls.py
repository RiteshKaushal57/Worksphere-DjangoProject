from django.urls import path

from .views import (
    OrganizationListView,
    OrganizationCreateView,
    OrganizationDetailView,
    OrganizationMemberAddView,
    OrganizationMemberUpdateView,
    OrganizationMemberRemoveView,
)


app_name = "organizations_frontend"


urlpatterns = [

    path(
        "",
        OrganizationListView.as_view(),
        name="organization-list",
    ),

    path(
        "create/",
        OrganizationCreateView.as_view(),
        name="organization-create",
    ),

    path(
        "<int:pk>/",
        OrganizationDetailView.as_view(),
        name="organization-detail",
    ),

    path(
        "<int:pk>/members/add/",
        OrganizationMemberAddView.as_view(),
        name="organization-member-add",
    ),

    path(
        "<int:pk>/members/<int:membership_id>/edit/",
        OrganizationMemberUpdateView.as_view(),
        name="organization-member-update",
    ),

    path(
        "<int:pk>/members/<int:membership_id>/remove/",
        OrganizationMemberRemoveView.as_view(),
        name="organization-member-remove",
    ),

]