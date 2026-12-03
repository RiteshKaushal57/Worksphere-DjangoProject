from django.urls import path

from .views import (
    TeamCreateView,
    TeamListView,
    TeamDetailView,
    AddTeamMemberView,
    ListTeamMemberView,
    UpdateTeamMemberView,
    DeleteTeamMemberView
)


urlpatterns = [


    path(
        "<int:org_id>/teams/create/",
        TeamCreateView.as_view(),
        name="team-create"
    ),

    path(
        "<int:org_id>/teams/",
        TeamListView.as_view(),
        name="team-list"
    ),

    path(
        "<int:org_id>/teams/<int:team_id>/",
        TeamDetailView.as_view(),
        name="team-detail"
    ),


    path(
        "<int:org_id>/teams/<int:team_id>/members/",
        AddTeamMemberView.as_view(),
        name="add-team-member"
    ),

    path(
        "<int:org_id>/teams/<int:team_id>/members/list/",
        ListTeamMemberView.as_view(),
        name="team-member-list"
    ),

    path(
        "<int:org_id>/teams/<int:team_id>/members/<int:membership_id>/update/",
        UpdateTeamMemberView.as_view(),
        name="update-team-member"
    ),

    path(
        "<int:org_id>/teams/<int:team_id>/members/<int:membership_id>/delete/",
        DeleteTeamMemberView.as_view(),
        name="delete-team-member"
    ),

]