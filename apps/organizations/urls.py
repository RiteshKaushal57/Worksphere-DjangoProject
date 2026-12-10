from django.urls import path
from .views import (
    OrganizationCreateView,
    OrganizationListView,
    OrganizationDetailView,
    OrganizationUpdateView,
    AddOrganizationMemberView,
    OrganizationDeleteView,
    OrganizationMemberListView,
    OrganizationMemberDetailView

)

urlpatterns = [
    path("", OrganizationListView.as_view(), name="organization-list"),
    path("create/", OrganizationCreateView.as_view(), name="organization-create"),
    path("<int:pk>/", OrganizationDetailView.as_view(), name="organization-detail"),
    path("<int:pk>/update/", OrganizationUpdateView.as_view(), name="organization-update"),
    path("<int:pk>/delete/", OrganizationDeleteView.as_view(), name="organization-delete"),
    path(
    "<int:pk>/members/add/",
    AddOrganizationMemberView.as_view(),
    name="add-organization-member"
),
path(
    "<int:pk>/members/",
    OrganizationMemberListView.as_view(),
    name="organization-member-list"
),
path(
    "<int:pk>/members/<int:membership_id>/",
    OrganizationMemberDetailView.as_view(),
    name="organization-member-detail"
)

]