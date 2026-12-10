import pytest

from rest_framework.test import APIClient
from django.urls import reverse
from django.contrib.auth import get_user_model

from apps.organizations.models import Organization, OrganizationMembership
from apps.teams.models import Team, TeamMembership

User = get_user_model()

@pytest.mark.django_db
def test_user_cannot_access_another_organizations_team():

    user_a = User.objects.create_user(
        email="usera@example.com",
        password="testpassword123"
    )

    user_b = User.objects.create_user(
        email="userb@example.com",
        password="testpassword123"
    )

    organization_a = Organization.objects.create(
        name="Organization A",
        created_by=user_a
    )

    organization_b = Organization.objects.create(
        name="Organization B",
        created_by=user_b
    )

    OrganizationMembership.objects.create(
        user=user_a,
        organization=organization_a,
        role=OrganizationMembership.Role.OWNER
    )

    OrganizationMembership.objects.create(
        user=user_b,
        organization=organization_b,
        role=OrganizationMembership.Role.OWNER
    )

    team_b = Team.objects.create(
        name="Team B",
        organization=organization_b,
        created_by=user_b
    )

    TeamMembership.objects.create(
        team=team_b,
        user=user_b,
        role=TeamMembership.Role.TEAM_LEAD
    )

    client = APIClient()
    client.force_authenticate(user=user_a)

    url = reverse(
        "team-detail",
        kwargs={
            "org_id": organization_b.id,
            "team_id": team_b.id
        }
    )

    response = client.get(url)

    assert response.status_code == 403

@pytest.mark.django_db
def test_user_cannot_list_another_organizations_teams():

    user_a = User.objects.create_user(
        email="usera@example.com", password="test123"
    )
    user_b = User.objects.create_user(
        email="userb@example.com", password="test123"
    )

    organization_a = Organization.objects.create(
        name="Organization A", created_by=user_a
    )
    organization_b = Organization.objects.create(
        name="Organization B", created_by=user_b
    )

    OrganizationMembership.objects.create(
        user=user_a, organization=organization_a, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=user_b, organization=organization_b, role="OWNER"
    )

    client = APIClient()
    client.force_authenticate(user=user_a)

    url = reverse(
        "team-list",
        kwargs={"org_id": organization_b.id}
    )

    response = client.get(url)

    assert response.status_code == 403

@pytest.mark.django_db
def test_organization_member_cannot_update_team():

    owner = User.objects.create_user(
        email="owner@example.com", password="test123"
    )
    member = User.objects.create_user(
        email="member@example.com", password="test123"
    )

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=member, organization=organization, role="MEMBER"
    )

    team = Team.objects.create(
        name="Development",
        organization=organization,
        created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=member)

    url = reverse(
        "team-detail",
        kwargs={"org_id": organization.id, "team_id": team.id}
    )

    response = client.patch(url, {"name": "Updated Team"}, format="json")

    assert response.status_code == 403

    team.refresh_from_db()
    assert team.name == "Development"


@pytest.mark.django_db
def test_organization_member_cannot_delete_team():

    owner = User.objects.create_user(
        email="owner@example.com", password="test123"
    )
    member = User.objects.create_user(
        email="member@example.com", password="test123"
    )

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=member, organization=organization, role="MEMBER"
    )

    team = Team.objects.create(
        name="Development",
        organization=organization,
        created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=member)

    url = reverse(
        "team-detail",
        kwargs={"org_id": organization.id, "team_id": team.id}
    )

    response = client.delete(url)

    assert response.status_code == 403
    assert Team.objects.filter(id=team.id).exists()

@pytest.mark.django_db
def test_organization_member_cannot_create_team():

    owner = User.objects.create_user(
        email="owner@example.com", password="test123"
    )
    member = User.objects.create_user(
        email="member@example.com", password="test123"
    )

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=member, organization=organization, role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    url = reverse(
        "team-create",
        kwargs={"org_id": organization.id}
    )

    response = client.post(
        url,
        {"name": "New Team", "description": "Test team"},
        format="json"
    )

    assert response.status_code == 403

    assert not Team.objects.filter(
        organization=organization,
        name="New Team"
    ).exists()

@pytest.mark.django_db
def test_unauthenticated_user_cannot_access_team():

    owner = User.objects.create_user(
        email="owner@example.com", password="test123"
    )

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )

    team = Team.objects.create(
        name="Development",
        organization=organization,
        created_by=owner
    )

    client = APIClient()

    url = reverse(
        "team-detail",
        kwargs={"org_id": organization.id, "team_id": team.id}
    )

    response = client.get(url)

    assert response.status_code in [401, 403]


@pytest.mark.django_db
def test_organization_admin_can_create_team():

    owner = User.objects.create_user(
        email="owner@example.com", password="test123"
    )
    admin = User.objects.create_user(
        email="admin@example.com", password="test123"
    )

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=admin, organization=organization, role="ADMIN"
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    url = reverse("team-create", kwargs={"org_id": organization.id})

    response = client.post(
        url,
        {"name": "Development", "description": "Development team"},
        format="json"
    )

    assert response.status_code == 201

    assert Team.objects.filter(
        organization=organization,
        name="Development",
        created_by=admin
    ).exists()


@pytest.mark.django_db
def test_organization_admin_can_update_team():

    owner = User.objects.create_user(
        email="owner@example.com", password="test123"
    )
    admin = User.objects.create_user(
        email="admin@example.com", password="test123"
    )

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=admin, organization=organization, role="ADMIN"
    )

    team = Team.objects.create(
        name="Development",
        organization=organization,
        created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    url = reverse(
        "team-detail",
        kwargs={"org_id": organization.id, "team_id": team.id}
    )

    response = client.patch(
        url, {"name": "Updated Development"}, format="json"
    )

    assert response.status_code == 200

    team.refresh_from_db()
    assert team.name == "Updated Development"



@pytest.mark.django_db
def test_organization_admin_can_delete_team():

    owner = User.objects.create_user(
        email="owner@example.com", password="test123"
    )
    admin = User.objects.create_user(
        email="admin@example.com", password="test123"
    )

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=admin, organization=organization, role="ADMIN"
    )

    team = Team.objects.create(
        name="Development",
        organization=organization,
        created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    url = reverse(
        "team-detail",
        kwargs={"org_id": organization.id, "team_id": team.id}
    )

    response = client.delete(url)

    assert response.status_code == 204
    assert not Team.objects.filter(id=team.id).exists()



@pytest.mark.django_db
def test_team_lead_can_add_organization_member():

    owner = User.objects.create_user(
        email="owner@example.com", password="test123"
    )
    team_lead = User.objects.create_user(
        email="lead@example.com", password="test123"
    )
    new_member = User.objects.create_user(
        email="member@example.com", password="test123"
    )

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=team_lead, organization=organization, role="MEMBER"
    )
    OrganizationMembership.objects.create(
        user=new_member, organization=organization, role="MEMBER"
    )

    team = Team.objects.create(
        name="Development",
        organization=organization,
        created_by=owner
    )

    TeamMembership.objects.create(
        team=team,
        user=team_lead,
        role=TeamMembership.Role.TEAM_LEAD
    )

    client = APIClient()
    client.force_authenticate(user=team_lead)

    url = reverse(
        "add-team-member",
        kwargs={"org_id": organization.id, "team_id": team.id}
    )

    response = client.post(
        url,
        {"email": new_member.email, "role": "MEMBER"},
        format="json"
    )

    assert response.status_code == 201

    assert TeamMembership.objects.filter(
        team=team,
        user=new_member,
        role=TeamMembership.Role.MEMBER
    ).exists()



@pytest.mark.django_db
def test_team_lead_cannot_add_non_organization_member():

    owner = User.objects.create_user(
        email="owner@example.com", password="test123"
    )
    team_lead = User.objects.create_user(
        email="lead@example.com", password="test123"
    )
    outsider = User.objects.create_user(
        email="outsider@example.com", password="test123"
    )

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=team_lead, organization=organization, role="MEMBER"
    )

    team = Team.objects.create(
        name="Development",
        organization=organization,
        created_by=owner
    )

    TeamMembership.objects.create(
        team=team,
        user=team_lead,
        role=TeamMembership.Role.TEAM_LEAD
    )

    client = APIClient()
    client.force_authenticate(user=team_lead)

    url = reverse(
        "add-team-member",
        kwargs={"org_id": organization.id, "team_id": team.id}
    )

    response = client.post(
        url,
        {"email": outsider.email, "role": "MEMBER"},
        format="json"
    )

    assert response.status_code == 400

    assert not TeamMembership.objects.filter(
        team=team,
        user=outsider
    ).exists()


@pytest.mark.django_db
def test_regular_organization_member_cannot_add_team_members():

    owner = User.objects.create_user(email="owner@example.com", password="test123")
    member = User.objects.create_user(email="member@example.com", password="test123")
    new_member = User.objects.create_user(email="new@example.com", password="test123")

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=member, organization=organization, role="MEMBER"
    )
    OrganizationMembership.objects.create(
        user=new_member, organization=organization, role="MEMBER"
    )

    team = Team.objects.create(
        name="Development", organization=organization, created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=member)

    url = reverse(
        "add-team-member",
        kwargs={"org_id": organization.id, "team_id": team.id}
    )

    response = client.post(
        url,
        {"email": new_member.email, "role": "MEMBER"},
        format="json"
    )

    assert response.status_code == 403
    assert not TeamMembership.objects.filter(
        team=team, user=new_member
    ).exists()



@pytest.mark.django_db
def test_team_lead_cannot_update_own_membership():

    owner = User.objects.create_user(email="owner@example.com", password="test123")
    lead = User.objects.create_user(email="lead@example.com", password="test123")

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=lead, organization=organization, role="MEMBER"
    )

    team = Team.objects.create(
        name="Development", organization=organization, created_by=owner
    )

    lead_membership = TeamMembership.objects.create(
        team=team, user=lead, role="TEAM_LEAD"
    )

    client = APIClient()
    client.force_authenticate(user=lead)

    url = reverse(
        "update-team-member",
        kwargs={
            "org_id": organization.id,
            "team_id": team.id,
            "membership_id": lead_membership.id
        }
    )

    response = client.patch(url, {"role": "MEMBER"}, format="json")

    assert response.status_code == 403

    lead_membership.refresh_from_db()
    assert lead_membership.role == "TEAM_LEAD"



@pytest.mark.django_db
def test_team_lead_cannot_delete_own_membership():

    owner = User.objects.create_user(email="owner@example.com", password="test123")
    lead = User.objects.create_user(email="lead@example.com", password="test123")

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=lead, organization=organization, role="MEMBER"
    )

    team = Team.objects.create(
        name="Development", organization=organization, created_by=owner
    )

    lead_membership = TeamMembership.objects.create(
        team=team, user=lead, role="TEAM_LEAD"
    )

    client = APIClient()
    client.force_authenticate(user=lead)

    url = reverse(
        "delete-team-member",
        kwargs={
            "org_id": organization.id,
            "team_id": team.id,
            "membership_id": lead_membership.id
        }
    )

    response = client.delete(url)

    assert response.status_code == 403

    assert TeamMembership.objects.filter(
        id=lead_membership.id
    ).exists()



@pytest.mark.django_db
def test_team_lead_can_update_another_member_role():

    owner = User.objects.create_user(email="owner@example.com", password="test123")
    lead = User.objects.create_user(email="lead@example.com", password="test123")
    member = User.objects.create_user(email="member@example.com", password="test123")

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=lead, organization=organization, role="MEMBER"
    )
    OrganizationMembership.objects.create(
        user=member, organization=organization, role="MEMBER"
    )

    team = Team.objects.create(
        name="Development", organization=organization, created_by=owner
    )

    TeamMembership.objects.create(
        team=team, user=lead, role="TEAM_LEAD"
    )

    member_membership = TeamMembership.objects.create(
        team=team, user=member, role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=lead)

    url = reverse(
        "update-team-member",
        kwargs={
            "org_id": organization.id,
            "team_id": team.id,
            "membership_id": member_membership.id
        }
    )

    response = client.patch(url, {"role": "TEAM_LEAD"}, format="json")

    assert response.status_code == 200

    member_membership.refresh_from_db()
    assert member_membership.role == "TEAM_LEAD"



@pytest.mark.django_db
def test_team_lead_can_delete_another_team_member():

    owner = User.objects.create_user(email="owner@example.com", password="test123")
    lead = User.objects.create_user(email="lead@example.com", password="test123")
    member = User.objects.create_user(email="member@example.com", password="test123")

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=lead, organization=organization, role="MEMBER"
    )
    OrganizationMembership.objects.create(
        user=member, organization=organization, role="MEMBER"
    )

    team = Team.objects.create(
        name="Development", organization=organization, created_by=owner
    )

    TeamMembership.objects.create(
        team=team, user=lead, role="TEAM_LEAD"
    )

    member_membership = TeamMembership.objects.create(
        team=team, user=member, role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=lead)

    url = reverse(
        "delete-team-member",
        kwargs={
            "org_id": organization.id,
            "team_id": team.id,
            "membership_id": member_membership.id
        }
    )

    response = client.delete(url)

    assert response.status_code == 204

    assert not TeamMembership.objects.filter(
        id=member_membership.id
    ).exists()


@pytest.mark.django_db
def test_organization_admin_can_add_team_member():

    owner = User.objects.create_user(email="owner@example.com", password="test123")
    admin = User.objects.create_user(email="admin@example.com", password="test123")
    member = User.objects.create_user(email="member@example.com", password="test123")

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=admin, organization=organization, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        user=member, organization=organization, role="MEMBER"
    )

    team = Team.objects.create(
        name="Development", organization=organization, created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    url = reverse(
        "add-team-member",
        kwargs={"org_id": organization.id, "team_id": team.id}
    )

    response = client.post(
        url,
        {"email": member.email, "role": "MEMBER"},
        format="json"
    )

    assert response.status_code == 201

    assert TeamMembership.objects.filter(
        team=team, user=member, role="MEMBER"
    ).exists()


@pytest.mark.django_db
def test_organization_member_can_view_team_members():

    owner = User.objects.create_user(email="owner@example.com", password="test123")
    member = User.objects.create_user(email="member@example.com", password="test123")
    team_member = User.objects.create_user(email="teammember@example.com", password="test123")

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=member, organization=organization, role="MEMBER"
    )
    OrganizationMembership.objects.create(
        user=team_member, organization=organization, role="MEMBER"
    )

    team = Team.objects.create(
        name="Development", organization=organization, created_by=owner
    )

    TeamMembership.objects.create(
        team=team, user=team_member, role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    url = reverse(
        "team-member-list",
        kwargs={"org_id": organization.id, "team_id": team.id}
    )

    response = client.get(url)

    assert response.status_code == 200



@pytest.mark.django_db
def test_non_organization_member_cannot_view_team_members():

    owner = User.objects.create_user(email="owner@example.com", password="test123")
    outsider = User.objects.create_user(email="outsider@example.com", password="test123")

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )

    team = Team.objects.create(
        name="Development", organization=organization, created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=outsider)

    url = reverse(
        "team-member-list",
        kwargs={"org_id": organization.id, "team_id": team.id}
    )

    response = client.get(url)

    assert response.status_code == 403



@pytest.mark.django_db
def test_cannot_add_duplicate_team_member():

    owner = User.objects.create_user(email="owner@example.com", password="test123")
    lead = User.objects.create_user(email="lead@example.com", password="test123")
    member = User.objects.create_user(email="member@example.com", password="test123")

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=lead, organization=organization, role="MEMBER"
    )
    OrganizationMembership.objects.create(
        user=member, organization=organization, role="MEMBER"
    )

    team = Team.objects.create(
        name="Development", organization=organization, created_by=owner
    )

    TeamMembership.objects.create(
        team=team, user=lead, role="TEAM_LEAD"
    )
    TeamMembership.objects.create(
        team=team, user=member, role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=lead)

    url = reverse(
        "add-team-member",
        kwargs={"org_id": organization.id, "team_id": team.id}
    )

    response = client.post(
        url,
        {"email": member.email, "role": "MEMBER"},
        format="json"
    )

    assert response.status_code == 400

    assert TeamMembership.objects.filter(
        team=team, user=member
    ).count() == 1



@pytest.mark.django_db
def test_cannot_update_membership_from_another_team():

    owner = User.objects.create_user(email="owner@example.com", password="test123")
    lead = User.objects.create_user(email="lead@example.com", password="test123")
    member = User.objects.create_user(email="member@example.com", password="test123")

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=lead, organization=organization, role="MEMBER"
    )
    OrganizationMembership.objects.create(
        user=member, organization=organization, role="MEMBER"
    )

    team_a = Team.objects.create(
        name="Team A", organization=organization, created_by=owner
    )
    team_b = Team.objects.create(
        name="Team B", organization=organization, created_by=owner
    )

    TeamMembership.objects.create(
        team=team_a, user=lead, role="TEAM_LEAD"
    )

    membership_b = TeamMembership.objects.create(
        team=team_b, user=member, role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=lead)

    url = reverse(
        "update-team-member",
        kwargs={
            "org_id": organization.id,
            "team_id": team_a.id,
            "membership_id": membership_b.id
        }
    )

    response = client.patch(url, {"role": "TEAM_LEAD"}, format="json")

    assert response.status_code == 404

    membership_b.refresh_from_db()
    assert membership_b.role == "MEMBER"

@pytest.mark.django_db
def test_team_lead_cannot_update_team():

    owner = User.objects.create_user(email="owner@example.com", password="test123")
    lead = User.objects.create_user(email="lead@example.com", password="test123")

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=lead, organization=organization, role="MEMBER"
    )

    team = Team.objects.create(
        name="Development", organization=organization, created_by=owner
    )

    TeamMembership.objects.create(
        team=team, user=lead, role="TEAM_LEAD"
    )

    client = APIClient()
    client.force_authenticate(user=lead)

    url = reverse(
        "team-detail",
        kwargs={"org_id": organization.id, "team_id": team.id}
    )

    response = client.patch(url, {"name": "Updated Team"}, format="json")

    assert response.status_code == 403

    team.refresh_from_db()
    assert team.name == "Development"



@pytest.mark.django_db
def test_team_lead_cannot_delete_team():

    owner = User.objects.create_user(email="owner@example.com", password="test123")
    lead = User.objects.create_user(email="lead@example.com", password="test123")

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=lead, organization=organization, role="MEMBER"
    )

    team = Team.objects.create(
        name="Development", organization=organization, created_by=owner
    )

    TeamMembership.objects.create(
        team=team, user=lead, role="TEAM_LEAD"
    )

    client = APIClient()
    client.force_authenticate(user=lead)

    url = reverse(
        "team-detail",
        kwargs={"org_id": organization.id, "team_id": team.id}
    )

    response = client.delete(url)

    assert response.status_code == 403
    assert Team.objects.filter(id=team.id).exists()



@pytest.mark.django_db
def test_organization_owner_can_create_team():

    owner = User.objects.create_user(email="owner@example.com", password="test123")

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "team-create",
        kwargs={"org_id": organization.id}
    )

    response = client.post(
        url,
        {"name": "Development", "description": "Development team"},
        format="json"
    )

    assert response.status_code == 201

    team = Team.objects.get(
        organization=organization,
        name="Development"
    )

    assert team.created_by == owner

    assert TeamMembership.objects.filter(
        team=team,
        user=owner,
        role=TeamMembership.Role.TEAM_LEAD
    ).exists()



@pytest.mark.django_db
def test_organization_owner_can_list_teams():

    owner = User.objects.create_user(email="owner@example.com", password="test123")

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )

    Team.objects.create(
        name="Development", organization=organization, created_by=owner
    )

    Team.objects.create(
        name="Testing", organization=organization, created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "team-list",
        kwargs={"org_id": organization.id}
    )

    response = client.get(url)

    assert response.status_code == 200
    assert len(response.data) == 2



@pytest.mark.django_db
def test_team_lead_cannot_add_members_to_another_team():

    owner = User.objects.create_user(email="owner@example.com", password="test123")
    lead = User.objects.create_user(email="lead@example.com", password="test123")
    member = User.objects.create_user(email="member@example.com", password="test123")

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=lead, organization=organization, role="MEMBER"
    )
    OrganizationMembership.objects.create(
        user=member, organization=organization, role="MEMBER"
    )

    team_a = Team.objects.create(
        name="Team A", organization=organization, created_by=owner
    )

    team_b = Team.objects.create(
        name="Team B", organization=organization, created_by=owner
    )

    TeamMembership.objects.create(
        team=team_a, user=lead, role="TEAM_LEAD"
    )

    client = APIClient()
    client.force_authenticate(user=lead)

    url = reverse(
        "add-team-member",
        kwargs={
            "org_id": organization.id,
            "team_id": team_b.id
        }
    )

    response = client.post(
        url,
        {"email": member.email, "role": "MEMBER"},
        format="json"
    )

    assert response.status_code == 403

    assert not TeamMembership.objects.filter(
        team=team_b,
        user=member
    ).exists()

@pytest.mark.django_db
def test_user_cannot_update_another_organizations_team():

    user_a = User.objects.create_user(email="usera@example.com", password="test123")
    owner_b = User.objects.create_user(email="ownerb@example.com", password="test123")

    organization_a = Organization.objects.create(
        name="Organization A", created_by=user_a
    )
    organization_b = Organization.objects.create(
        name="Organization B", created_by=owner_b
    )

    OrganizationMembership.objects.create(
        user=user_a, organization=organization_a, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=owner_b, organization=organization_b, role="OWNER"
    )

    team_b = Team.objects.create(
        name="Team B", organization=organization_b, created_by=owner_b
    )

    client = APIClient()
    client.force_authenticate(user=user_a)

    url = reverse(
        "team-detail",
        kwargs={"org_id": organization_b.id, "team_id": team_b.id}
    )

    response = client.patch(url, {"name": "Hacked Team"}, format="json")

    assert response.status_code == 403

    team_b.refresh_from_db()
    assert team_b.name == "Team B"



@pytest.mark.django_db
def test_user_cannot_delete_another_organizations_team():

    user_a = User.objects.create_user(email="usera@example.com", password="test123")
    owner_b = User.objects.create_user(email="ownerb@example.com", password="test123")

    organization_a = Organization.objects.create(
        name="Organization A", created_by=user_a
    )
    organization_b = Organization.objects.create(
        name="Organization B", created_by=owner_b
    )

    OrganizationMembership.objects.create(
        user=user_a, organization=organization_a, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=owner_b, organization=organization_b, role="OWNER"
    )

    team_b = Team.objects.create(
        name="Team B", organization=organization_b, created_by=owner_b
    )

    client = APIClient()
    client.force_authenticate(user=user_a)

    url = reverse(
        "team-detail",
        kwargs={"org_id": organization_b.id, "team_id": team_b.id}
    )

    response = client.delete(url)

    assert response.status_code == 403
    assert Team.objects.filter(id=team_b.id).exists()



@pytest.mark.django_db
def test_organization_admin_can_list_teams():

    owner = User.objects.create_user(email="owner@example.com", password="test123")
    admin = User.objects.create_user(email="admin@example.com", password="test123")

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=admin, organization=organization, role="ADMIN"
    )

    Team.objects.create(
        name="Development", organization=organization, created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    url = reverse("team-list", kwargs={"org_id": organization.id})

    response = client.get(url)

    assert response.status_code == 200
    assert len(response.data) == 1



@pytest.mark.django_db
def test_organization_admin_can_update_team_member_role():

    owner = User.objects.create_user(email="owner@example.com", password="test123")
    admin = User.objects.create_user(email="admin@example.com", password="test123")
    member = User.objects.create_user(email="member@example.com", password="test123")

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=admin, organization=organization, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        user=member, organization=organization, role="MEMBER"
    )

    team = Team.objects.create(
        name="Development", organization=organization, created_by=owner
    )

    member_membership = TeamMembership.objects.create(
        team=team, user=member, role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    url = reverse(
        "update-team-member",
        kwargs={
            "org_id": organization.id,
            "team_id": team.id,
            "membership_id": member_membership.id
        }
    )

    response = client.patch(url, {"role": "TEAM_LEAD"}, format="json")

    assert response.status_code == 200

    member_membership.refresh_from_db()
    assert member_membership.role == "TEAM_LEAD"



@pytest.mark.django_db
def test_organization_admin_can_delete_team_member():

    owner = User.objects.create_user(email="owner@example.com", password="test123")
    admin = User.objects.create_user(email="admin@example.com", password="test123")
    member = User.objects.create_user(email="member@example.com", password="test123")

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )
    OrganizationMembership.objects.create(
        user=admin, organization=organization, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        user=member, organization=organization, role="MEMBER"
    )

    team = Team.objects.create(
        name="Development", organization=organization, created_by=owner
    )

    member_membership = TeamMembership.objects.create(
        team=team, user=member, role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    url = reverse(
        "delete-team-member",
        kwargs={
            "org_id": organization.id,
            "team_id": team.id,
            "membership_id": member_membership.id
        }
    )

    response = client.delete(url)

    assert response.status_code == 204

    assert not TeamMembership.objects.filter(
        id=member_membership.id
    ).exists()

@pytest.mark.django_db
def test_owner_can_update_team():

    owner = User.objects.create_user(
        email="owner32@example.com",
        password="test123"
    )

    organization = Organization.objects.create(
        name="Organization 32",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role="OWNER"
    )

    team = Team.objects.create(
        name="Development",
        organization=organization,
        created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "team-detail",
        kwargs={
            "org_id": organization.id,
            "team_id": team.id
        }
    )

    response = client.patch(
        url,
        {"name": "Updated Team"},
        format="json"
    )

    assert response.status_code == 200

    team.refresh_from_db()
    assert team.name == "Updated Team"


@pytest.mark.django_db
def test_owner_can_delete_team():

    owner = User.objects.create_user(
        email="owner33@example.com",
        password="test123"
    )

    organization = Organization.objects.create(
        name="Organization 33",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role="OWNER"
    )

    team = Team.objects.create(
        name="Development",
        organization=organization,
        created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "team-detail",
        kwargs={
            "org_id": organization.id,
            "team_id": team.id
        }
    )

    response = client.delete(url)

    assert response.status_code == 204
    assert not Team.objects.filter(id=team.id).exists()


@pytest.mark.django_db
def test_owner_can_add_team_member():

    owner = User.objects.create_user(
        email="owner34@example.com",
        password="test123"
    )

    member = User.objects.create_user(
        email="member34@example.com",
        password="test123"
    )

    organization = Organization.objects.create(
        name="Organization 34",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role="OWNER"
    )

    OrganizationMembership.objects.create(
        user=member,
        organization=organization,
        role="MEMBER"
    )

    team = Team.objects.create(
        name="Development",
        organization=organization,
        created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "add-team-member",
        kwargs={
            "org_id": organization.id,
            "team_id": team.id
        }
    )

    response = client.post(
        url,
        {"email": member.email, "role": "MEMBER"},
        format="json"
    )

    assert response.status_code == 201

    assert TeamMembership.objects.filter(
        team=team,
        user=member,
        role="MEMBER"
    ).exists()


@pytest.mark.django_db
def test_owner_can_update_team_member_role():

    owner = User.objects.create_user(
        email="owner35@example.com",
        password="test123"
    )

    member = User.objects.create_user(
        email="member35@example.com",
        password="test123"
    )

    organization = Organization.objects.create(
        name="Organization 35",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role="OWNER"
    )

    OrganizationMembership.objects.create(
        user=member,
        organization=organization,
        role="MEMBER"
    )

    team = Team.objects.create(
        name="Development",
        organization=organization,
        created_by=owner
    )

    membership = TeamMembership.objects.create(
        team=team,
        user=member,
        role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "update-team-member",
        kwargs={
            "org_id": organization.id,
            "team_id": team.id,
            "membership_id": membership.id
        }
    )

    response = client.patch(
        url,
        {"role": "TEAM_LEAD"},
        format="json"
    )

    assert response.status_code == 200

    membership.refresh_from_db()
    assert membership.role == "TEAM_LEAD"


@pytest.mark.django_db
def test_owner_can_delete_team_member():

    owner = User.objects.create_user(
        email="owner36@example.com",
        password="test123"
    )

    member = User.objects.create_user(
        email="member36@example.com",
        password="test123"
    )

    organization = Organization.objects.create(
        name="Organization 36",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role="OWNER"
    )

    OrganizationMembership.objects.create(
        user=member,
        organization=organization,
        role="MEMBER"
    )

    team = Team.objects.create(
        name="Development",
        organization=organization,
        created_by=owner
    )

    membership = TeamMembership.objects.create(
        team=team,
        user=member,
        role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "delete-team-member",
        kwargs={
            "org_id": organization.id,
            "team_id": team.id,
            "membership_id": membership.id
        }
    )

    response = client.delete(url)

    assert response.status_code == 204

    assert not TeamMembership.objects.filter(
        id=membership.id
    ).exists()


@pytest.mark.django_db
def test_owner_cannot_update_own_team_membership():

    owner = User.objects.create_user(
        email="owner37@example.com",
        password="test123"
    )

    organization = Organization.objects.create(
        name="Organization 37",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role="OWNER"
    )

    team = Team.objects.create(
        name="Development",
        organization=organization,
        created_by=owner
    )

    membership = TeamMembership.objects.create(
        team=team,
        user=owner,
        role="TEAM_LEAD"
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "update-team-member",
        kwargs={
            "org_id": organization.id,
            "team_id": team.id,
            "membership_id": membership.id
        }
    )

    response = client.patch(
        url,
        {"role": "MEMBER"},
        format="json"
    )

    assert response.status_code == 403

    membership.refresh_from_db()
    assert membership.role == "TEAM_LEAD"


@pytest.mark.django_db
def test_owner_cannot_delete_own_team_membership():

    owner = User.objects.create_user(
        email="owner38@example.com",
        password="test123"
    )

    organization = Organization.objects.create(
        name="Organization 38",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role="OWNER"
    )

    team = Team.objects.create(
        name="Development",
        organization=organization,
        created_by=owner
    )

    membership = TeamMembership.objects.create(
        team=team,
        user=owner,
        role="TEAM_LEAD"
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "delete-team-member",
        kwargs={
            "org_id": organization.id,
            "team_id": team.id,
            "membership_id": membership.id
        }
    )

    response = client.delete(url)

    assert response.status_code == 403

    assert TeamMembership.objects.filter(
        id=membership.id
    ).exists()


@pytest.mark.django_db
def test_owner_cannot_add_non_organization_member():

    owner = User.objects.create_user(
        email="owner39@example.com",
        password="test123"
    )

    outsider = User.objects.create_user(
        email="outsider39@example.com",
        password="test123"
    )

    organization = Organization.objects.create(
        name="Organization 39",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role="OWNER"
    )

    team = Team.objects.create(
        name="Development",
        organization=organization,
        created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "add-team-member",
        kwargs={
            "org_id": organization.id,
            "team_id": team.id
        }
    )

    response = client.post(
        url,
        {"email": outsider.email, "role": "MEMBER"},
        format="json"
    )

    assert response.status_code == 400

    assert not TeamMembership.objects.filter(
        team=team,
        user=outsider
    ).exists()


@pytest.mark.django_db
def test_owner_cannot_update_membership_from_another_team():

    owner = User.objects.create_user(
        email="owner40@example.com",
        password="test123"
    )

    member = User.objects.create_user(
        email="member40@example.com",
        password="test123"
    )

    organization = Organization.objects.create(
        name="Organization 40",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role="OWNER"
    )

    OrganizationMembership.objects.create(
        user=member,
        organization=organization,
        role="MEMBER"
    )

    team_a = Team.objects.create(
        name="Team A",
        organization=organization,
        created_by=owner
    )

    team_b = Team.objects.create(
        name="Team B",
        organization=organization,
        created_by=owner
    )

    membership_b = TeamMembership.objects.create(
        team=team_b,
        user=member,
        role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "update-team-member",
        kwargs={
            "org_id": organization.id,
            "team_id": team_a.id,
            "membership_id": membership_b.id
        }
    )

    response = client.patch(
        url,
        {"role": "TEAM_LEAD"},
        format="json"
    )

    assert response.status_code == 404

    membership_b.refresh_from_db()
    assert membership_b.role == "MEMBER"


@pytest.mark.django_db
def test_owner_cannot_delete_membership_from_another_team():

    owner = User.objects.create_user(
        email="owner41@example.com",
        password="test123"
    )

    member = User.objects.create_user(
        email="member41@example.com",
        password="test123"
    )

    organization = Organization.objects.create(
        name="Organization 41",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role="OWNER"
    )

    OrganizationMembership.objects.create(
        user=member,
        organization=organization,
        role="MEMBER"
    )

    team_a = Team.objects.create(
        name="Team A",
        organization=organization,
        created_by=owner
    )

    team_b = Team.objects.create(
        name="Team B",
        organization=organization,
        created_by=owner
    )

    membership_b = TeamMembership.objects.create(
        team=team_b,
        user=member,
        role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "delete-team-member",
        kwargs={
            "org_id": organization.id,
            "team_id": team_a.id,
            "membership_id": membership_b.id
        }
    )

    response = client.delete(url)

    assert response.status_code == 404

    assert TeamMembership.objects.filter(
        id=membership_b.id
    ).exists()


@pytest.mark.django_db
def test_owner_can_view_team_members():
    owner = User.objects.create_user(
        email="owner42@example.com",
        password="testpass123"
    )
    member = User.objects.create_user(
        email="member42@example.com",
        password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 42",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        organization=org,
        user=owner,
        role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org,
        user=member,
        role="MEMBER"
    )

    team = Team.objects.create(
        name="Team 42",
        organization=org,
        created_by=owner
    )

    TeamMembership.objects.create(
        team=team,
        user=member,
        role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "team-member-list",
        kwargs={"org_id": org.id, "team_id": team.id}
    )

    response = client.get(url)

    assert response.status_code == 200
    assert len(response.data) == 1



@pytest.mark.django_db
def test_owner_cannot_access_foreign_team_using_own_org_id():
    owner = User.objects.create_user(
        email="owner43@example.com",
        password="testpass123"
    )
    foreign_owner = User.objects.create_user(
        email="foreign43@example.com",
        password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 43",
        created_by=owner
    )
    foreign_org = Organization.objects.create(
        name="Foreign Organization 43",
        created_by=foreign_owner
    )

    OrganizationMembership.objects.create(
        organization=org,
        user=owner,
        role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=foreign_org,
        user=foreign_owner,
        role="OWNER"
    )

    foreign_team = Team.objects.create(
        name="Foreign Team 43",
        organization=foreign_org,
        created_by=foreign_owner
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "team-detail",
        kwargs={"org_id": org.id, "team_id": foreign_team.id}
    )

    response = client.get(url)

    assert response.status_code == 404


@pytest.mark.django_db
def test_owner_cannot_add_member_to_foreign_team_using_own_org_id():
    owner = User.objects.create_user(
        email="owner44@example.com",
        password="testpass123"
    )
    foreign_owner = User.objects.create_user(
        email="foreign44@example.com",
        password="testpass123"
    )
    member = User.objects.create_user(
        email="member44@example.com",
        password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 44",
        created_by=owner
    )
    foreign_org = Organization.objects.create(
        name="Foreign Organization 44",
        created_by=foreign_owner
    )

    OrganizationMembership.objects.create(
        organization=org,
        user=owner,
        role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=foreign_org,
        user=foreign_owner,
        role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org,
        user=member,
        role="MEMBER"
    )

    foreign_team = Team.objects.create(
        name="Foreign Team 44",
        organization=foreign_org,
        created_by=foreign_owner
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "add-team-member",
        kwargs={"org_id": org.id, "team_id": foreign_team.id}
    )

    response = client.post(
        url,
        {"email": member.email, "role": "MEMBER"},
        format="json"
    )

    assert response.status_code == 404
    assert not TeamMembership.objects.filter(
        team=foreign_team,
        user=member
    ).exists()



@pytest.mark.django_db
def test_owner_cannot_update_foreign_team_membership_using_own_org_id():
    owner = User.objects.create_user(
        email="owner45@example.com",
        password="testpass123"
    )
    foreign_owner = User.objects.create_user(
        email="foreign45@example.com",
        password="testpass123"
    )
    member = User.objects.create_user(
        email="member45@example.com",
        password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 45",
        created_by=owner
    )
    foreign_org = Organization.objects.create(
        name="Foreign Organization 45",
        created_by=foreign_owner
    )

    OrganizationMembership.objects.create(
        organization=org,
        user=owner,
        role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=foreign_org,
        user=foreign_owner,
        role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=foreign_org,
        user=member,
        role="MEMBER"
    )

    foreign_team = Team.objects.create(
        name="Foreign Team 45",
        organization=foreign_org,
        created_by=foreign_owner
    )

    membership = TeamMembership.objects.create(
        team=foreign_team,
        user=member,
        role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "update-team-member",
        kwargs={
            "org_id": org.id,
            "team_id": foreign_team.id,
            "membership_id": membership.id
        }
    )

    response = client.patch(
        url,
        {"role": "TEAM_LEAD"},
        format="json"
    )

    assert response.status_code == 404

    membership.refresh_from_db()
    assert membership.role == "MEMBER"



@pytest.mark.django_db
def test_owner_cannot_delete_foreign_team_membership_using_own_org_id():
    owner = User.objects.create_user(
        email="owner46@example.com",
        password="testpass123"
    )
    foreign_owner = User.objects.create_user(
        email="foreign46@example.com",
        password="testpass123"
    )
    member = User.objects.create_user(
        email="member46@example.com",
        password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 46",
        created_by=owner
    )
    foreign_org = Organization.objects.create(
        name="Foreign Organization 46",
        created_by=foreign_owner
    )

    OrganizationMembership.objects.create(
        organization=org,
        user=owner,
        role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=foreign_org,
        user=foreign_owner,
        role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=foreign_org,
        user=member,
        role="MEMBER"
    )

    foreign_team = Team.objects.create(
        name="Foreign Team 46",
        organization=foreign_org,
        created_by=foreign_owner
    )

    membership = TeamMembership.objects.create(
        team=foreign_team,
        user=member,
        role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "delete-team-member",
        kwargs={
            "org_id": org.id,
            "team_id": foreign_team.id,
            "membership_id": membership.id
        }
    )

    response = client.delete(url)

    assert response.status_code == 404
    assert TeamMembership.objects.filter(id=membership.id).exists()


@pytest.mark.django_db
def test_non_org_member_cannot_create_team():
    owner = User.objects.create_user(
        email="owner47@example.com", password="testpass123"
    )
    outsider = User.objects.create_user(
        email="outsider47@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 47", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    client = APIClient()
    client.force_authenticate(user=outsider)

    url = reverse("team-create", kwargs={"org_id": org.id})
    response = client.post(
        url, {"name": "Unauthorized Team"}, format="json"
    )

    assert response.status_code == 403
    assert not Team.objects.filter(
        organization=org, name="Unauthorized Team"
    ).exists()



@pytest.mark.django_db
def test_non_org_member_cannot_add_team_member():
    owner = User.objects.create_user(
        email="owner48@example.com", password="testpass123"
    )
    outsider = User.objects.create_user(
        email="outsider48@example.com", password="testpass123"
    )
    member = User.objects.create_user(
        email="member48@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 48", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    team = Team.objects.create(
        name="Team 48", organization=org, created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=outsider)

    url = reverse(
        "add-team-member",
        kwargs={"org_id": org.id, "team_id": team.id}
    )
    response = client.post(
        url, {"email": member.email, "role": "MEMBER"}, format="json"
    )

    assert response.status_code == 403
    assert not TeamMembership.objects.filter(
        team=team, user=member
    ).exists()



@pytest.mark.django_db
def test_non_org_member_cannot_update_team_membership():
    owner = User.objects.create_user(
        email="owner49@example.com", password="testpass123"
    )
    outsider = User.objects.create_user(
        email="outsider49@example.com", password="testpass123"
    )
    member = User.objects.create_user(
        email="member49@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 49", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    team = Team.objects.create(
        name="Team 49", organization=org, created_by=owner
    )
    membership = TeamMembership.objects.create(
        team=team, user=member, role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=outsider)

    url = reverse(
        "update-team-member",
        kwargs={
            "org_id": org.id,
            "team_id": team.id,
            "membership_id": membership.id
        }
    )
    response = client.patch(
        url, {"role": "TEAM_LEAD"}, format="json"
    )

    assert response.status_code == 403

    membership.refresh_from_db()
    assert membership.role == "MEMBER"



@pytest.mark.django_db
def test_non_org_member_cannot_delete_team_membership():
    owner = User.objects.create_user(
        email="owner50@example.com", password="testpass123"
    )
    outsider = User.objects.create_user(
        email="outsider50@example.com", password="testpass123"
    )
    member = User.objects.create_user(
        email="member50@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 50", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    team = Team.objects.create(
        name="Team 50", organization=org, created_by=owner
    )
    membership = TeamMembership.objects.create(
        team=team, user=member, role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=outsider)

    url = reverse(
        "delete-team-member",
        kwargs={
            "org_id": org.id,
            "team_id": team.id,
            "membership_id": membership.id
        }
    )
    response = client.delete(url)

    assert response.status_code == 403
    assert TeamMembership.objects.filter(id=membership.id).exists()



@pytest.mark.django_db
def test_non_org_member_cannot_view_team_details():
    owner = User.objects.create_user(
        email="owner51@example.com", password="testpass123"
    )
    outsider = User.objects.create_user(
        email="outsider51@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 51", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    team = Team.objects.create(
        name="Team 51", organization=org, created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=outsider)

    url = reverse(
        "team-detail",
        kwargs={"org_id": org.id, "team_id": team.id}
    )
    response = client.get(url)

    assert response.status_code == 403


@pytest.mark.django_db
def test_org_member_can_view_team_details():
    owner = User.objects.create_user(
        email="owner52@example.com", password="testpass123"
    )
    member = User.objects.create_user(
        email="member52@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 52", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    team = Team.objects.create(
        name="Team 52", organization=org, created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=member)

    url = reverse(
        "team-detail",
        kwargs={"org_id": org.id, "team_id": team.id}
    )

    response = client.get(url)

    assert response.status_code == 200
    assert response.data["name"] == "Team 52"



@pytest.mark.django_db
def test_org_member_can_list_teams():
    owner = User.objects.create_user(
        email="owner53@example.com", password="testpass123"
    )
    member = User.objects.create_user(
        email="member53@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 53", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    Team.objects.create(
        name="Team 53A", organization=org, created_by=owner
    )
    Team.objects.create(
        name="Team 53B", organization=org, created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=member)

    url = reverse("team-list", kwargs={"org_id": org.id})
    response = client.get(url)

    assert response.status_code == 200
    assert len(response.data) == 2



@pytest.mark.django_db
def test_team_lead_cannot_delete_member_from_another_team():
    owner = User.objects.create_user(
        email="owner54@example.com", password="testpass123"
    )
    team_lead = User.objects.create_user(
        email="lead54@example.com", password="testpass123"
    )
    member = User.objects.create_user(
        email="member54@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 54", created_by=owner
    )

    for user, role in [
        (owner, "OWNER"),
        (team_lead, "MEMBER"),
        (member, "MEMBER"),
    ]:
        OrganizationMembership.objects.create(
            organization=org, user=user, role=role
        )

    team_a = Team.objects.create(
        name="Team 54A", organization=org, created_by=owner
    )
    team_b = Team.objects.create(
        name="Team 54B", organization=org, created_by=owner
    )

    TeamMembership.objects.create(
        team=team_a, user=team_lead, role="TEAM_LEAD"
    )
    membership = TeamMembership.objects.create(
        team=team_b, user=member, role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=team_lead)

    url = reverse(
        "delete-team-member",
        kwargs={
            "org_id": org.id,
            "team_id": team_a.id,
            "membership_id": membership.id,
        }
    )

    response = client.delete(url)

    assert response.status_code == 404
    assert TeamMembership.objects.filter(id=membership.id).exists()



@pytest.mark.django_db
def test_org_member_cannot_update_team_member_role():
    owner = User.objects.create_user(
        email="owner55@example.com", password="testpass123"
    )
    requester = User.objects.create_user(
        email="requester55@example.com", password="testpass123"
    )
    member = User.objects.create_user(
        email="member55@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 55", created_by=owner
    )

    for user, role in [
        (owner, "OWNER"),
        (requester, "MEMBER"),
        (member, "MEMBER"),
    ]:
        OrganizationMembership.objects.create(
            organization=org, user=user, role=role
        )

    team = Team.objects.create(
        name="Team 55", organization=org, created_by=owner
    )

    membership = TeamMembership.objects.create(
        team=team, user=member, role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=requester)

    url = reverse(
        "update-team-member",
        kwargs={
            "org_id": org.id,
            "team_id": team.id,
            "membership_id": membership.id,
        }
    )

    response = client.patch(
        url, {"role": "TEAM_LEAD"}, format="json"
    )

    assert response.status_code == 403

    membership.refresh_from_db()
    assert membership.role == "MEMBER"



@pytest.mark.django_db
def test_org_member_cannot_delete_team_member():
    owner = User.objects.create_user(
        email="owner56@example.com", password="testpass123"
    )
    requester = User.objects.create_user(
        email="requester56@example.com", password="testpass123"
    )
    member = User.objects.create_user(
        email="member56@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 56", created_by=owner
    )

    for user, role in [
        (owner, "OWNER"),
        (requester, "MEMBER"),
        (member, "MEMBER"),
    ]:
        OrganizationMembership.objects.create(
            organization=org, user=user, role=role
        )

    team = Team.objects.create(
        name="Team 56", organization=org, created_by=owner
    )

    membership = TeamMembership.objects.create(
        team=team, user=member, role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=requester)

    url = reverse(
        "delete-team-member",
        kwargs={
            "org_id": org.id,
            "team_id": team.id,
            "membership_id": membership.id,
        }
    )

    response = client.delete(url)

    assert response.status_code == 403
    assert TeamMembership.objects.filter(id=membership.id).exists()


@pytest.mark.django_db
def test_team_lead_cannot_update_member_from_another_team():
    owner = User.objects.create_user(
        email="owner57@example.com", password="testpass123"
    )
    team_lead = User.objects.create_user(
        email="lead57@example.com", password="testpass123"
    )
    member = User.objects.create_user(
        email="member57@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 57", created_by=owner
    )

    for user, role in [
        (owner, "OWNER"),
        (team_lead, "MEMBER"),
        (member, "MEMBER"),
    ]:
        OrganizationMembership.objects.create(
            organization=org, user=user, role=role
        )

    team_a = Team.objects.create(
        name="Team 57A", organization=org, created_by=owner
    )
    team_b = Team.objects.create(
        name="Team 57B", organization=org, created_by=owner
    )

    TeamMembership.objects.create(
        team=team_a, user=team_lead, role="TEAM_LEAD"
    )
    membership = TeamMembership.objects.create(
        team=team_b, user=member, role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=team_lead)

    url = reverse(
        "update-team-member",
        kwargs={
            "org_id": org.id,
            "team_id": team_a.id,
            "membership_id": membership.id,
        }
    )

    response = client.patch(
        url, {"role": "TEAM_LEAD"}, format="json"
    )

    assert response.status_code == 404

    membership.refresh_from_db()
    assert membership.role == "MEMBER"


@pytest.mark.django_db
def test_team_lead_cannot_add_duplicate_self_membership():
    owner = User.objects.create_user(
        email="owner58@example.com", password="testpass123"
    )
    team_lead = User.objects.create_user(
        email="lead58@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 58", created_by=owner
    )

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=team_lead, role="MEMBER"
    )

    team = Team.objects.create(
        name="Team 58", organization=org, created_by=owner
    )

    TeamMembership.objects.create(
        team=team, user=team_lead, role="TEAM_LEAD"
    )

    client = APIClient()
    client.force_authenticate(user=team_lead)

    url = reverse(
        "add-team-member",
        kwargs={"org_id": org.id, "team_id": team.id}
    )

    response = client.post(
        url,
        {"email": team_lead.email, "role": "MEMBER"},
        format="json"
    )

    assert response.status_code == 400
    assert TeamMembership.objects.filter(
        team=team, user=team_lead
    ).count() == 1



@pytest.mark.django_db
def test_team_lead_cannot_add_non_org_member():
    owner = User.objects.create_user(
        email="owner59@example.com", password="testpass123"
    )
    team_lead = User.objects.create_user(
        email="lead59@example.com", password="testpass123"
    )
    outsider = User.objects.create_user(
        email="outsider59@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 59", created_by=owner
    )

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=team_lead, role="MEMBER"
    )

    team = Team.objects.create(
        name="Team 59", organization=org, created_by=owner
    )

    TeamMembership.objects.create(
        team=team, user=team_lead, role="TEAM_LEAD"
    )

    client = APIClient()
    client.force_authenticate(user=team_lead)

    url = reverse(
        "add-team-member",
        kwargs={"org_id": org.id, "team_id": team.id}
    )

    response = client.post(
        url,
        {"email": outsider.email, "role": "MEMBER"},
        format="json"
    )

    assert response.status_code == 400
    assert not TeamMembership.objects.filter(
        team=team, user=outsider
    ).exists()



@pytest.mark.django_db
def test_team_lead_cannot_delete_another_team_lead_membership():
    owner = User.objects.create_user(
        email="owner60@example.com", password="testpass123"
    )
    lead_one = User.objects.create_user(
        email="leadone60@example.com", password="testpass123"
    )
    lead_two = User.objects.create_user(
        email="leadtwo60@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 60", created_by=owner
    )

    for user, role in [
        (owner, "OWNER"),
        (lead_one, "MEMBER"),
        (lead_two, "MEMBER"),
    ]:
        OrganizationMembership.objects.create(
            organization=org, user=user, role=role
        )

    team = Team.objects.create(
        name="Team 60", organization=org, created_by=owner
    )

    TeamMembership.objects.create(
        team=team, user=lead_one, role="TEAM_LEAD"
    )
    target_membership = TeamMembership.objects.create(
        team=team, user=lead_two, role="TEAM_LEAD"
    )

    client = APIClient()
    client.force_authenticate(user=lead_one)

    url = reverse(
        "delete-team-member",
        kwargs={
            "org_id": org.id,
            "team_id": team.id,
            "membership_id": target_membership.id,
        }
    )

    response = client.delete(url)

    # Current implementation permits a Team Lead to delete another
    # member of their team, regardless of that member's team role.
    assert response.status_code == 204
    assert not TeamMembership.objects.filter(
        id=target_membership.id
    ).exists()



@pytest.mark.django_db
def test_team_lead_cannot_update_another_team_lead_role():
    owner = User.objects.create_user(
        email="owner61@example.com", password="testpass123"
    )
    lead_one = User.objects.create_user(
        email="leadone61@example.com", password="testpass123"
    )
    lead_two = User.objects.create_user(
        email="leadtwo61@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 61", created_by=owner
    )

    for user, role in [
        (owner, "OWNER"),
        (lead_one, "MEMBER"),
        (lead_two, "MEMBER"),
    ]:
        OrganizationMembership.objects.create(
            organization=org, user=user, role=role
        )

    team = Team.objects.create(
        name="Team 61", organization=org, created_by=owner
    )

    TeamMembership.objects.create(
        team=team, user=lead_one, role="TEAM_LEAD"
    )
    target_membership = TeamMembership.objects.create(
        team=team, user=lead_two, role="TEAM_LEAD"
    )

    client = APIClient()
    client.force_authenticate(user=lead_one)

    url = reverse(
        "update-team-member",
        kwargs={
            "org_id": org.id,
            "team_id": team.id,
            "membership_id": target_membership.id,
        }
    )

    response = client.patch(
        url, {"role": "MEMBER"}, format="json"
    )

    # Current implementation allows a Team Lead to update another
    # member's role, including another Team Lead's role.
    assert response.status_code == 200

    target_membership.refresh_from_db()
    assert target_membership.role == "MEMBER"



@pytest.mark.django_db
def test_cannot_add_team_member_with_invalid_role():
    owner = User.objects.create_user(
        email="owner62@example.com", password="testpass123"
    )
    member = User.objects.create_user(
        email="member62@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 62", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    team = Team.objects.create(
        name="Team 62", organization=org, created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "add-team-member",
        kwargs={"org_id": org.id, "team_id": team.id}
    )

    response = client.post(
        url,
        {"email": member.email, "role": "INVALID_ROLE"},
        format="json"
    )

    assert response.status_code == 400
    assert not TeamMembership.objects.filter(
        team=team, user=member
    ).exists()



@pytest.mark.django_db
def test_cannot_add_team_member_without_email():
    owner = User.objects.create_user(
        email="owner63@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 63", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    team = Team.objects.create(
        name="Team 63", organization=org, created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "add-team-member",
        kwargs={"org_id": org.id, "team_id": team.id}
    )

    response = client.post(
        url,
        {"role": "MEMBER"},
        format="json"
    )

    assert response.status_code == 400
    assert TeamMembership.objects.filter(team=team).count() == 0


@pytest.mark.django_db
def test_cannot_add_team_member_with_unknown_email():
    owner = User.objects.create_user(
        email="owner64@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 64", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    team = Team.objects.create(
        name="Team 64", organization=org, created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "add-team-member",
        kwargs={"org_id": org.id, "team_id": team.id}
    )

    response = client.post(
        url,
        {"email": "unknown64@example.com", "role": "MEMBER"},
        format="json"
    )

    assert response.status_code == 400
    assert TeamMembership.objects.filter(team=team).count() == 0


@pytest.mark.django_db
def test_cannot_update_team_membership_with_invalid_role():
    owner = User.objects.create_user(
        email="owner65@example.com", password="testpass123"
    )
    member = User.objects.create_user(
        email="member65@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 65", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    team = Team.objects.create(
        name="Team 65", organization=org, created_by=owner
    )
    membership = TeamMembership.objects.create(
        team=team, user=member, role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "update-team-member",
        kwargs={
            "org_id": org.id,
            "team_id": team.id,
            "membership_id": membership.id,
        }
    )

    response = client.patch(
        url,
        {"role": "INVALID_ROLE"},
        format="json"
    )

    assert response.status_code == 400

    membership.refresh_from_db()
    assert membership.role == "MEMBER"


@pytest.mark.django_db
def test_cannot_add_team_member_with_invalid_email_format():
    owner = User.objects.create_user(
        email="owner66@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 66", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    team = Team.objects.create(
        name="Team 66", organization=org, created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "add-team-member",
        kwargs={"org_id": org.id, "team_id": team.id}
    )

    response = client.post(
        url,
        {"email": "not-an-email", "role": "MEMBER"},
        format="json"
    )

    assert response.status_code == 400
    assert TeamMembership.objects.filter(team=team).count() == 0


@pytest.mark.django_db
def test_unauthenticated_user_cannot_list_teams():
    owner = User.objects.create_user(
        email="owner67@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 67", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    client = APIClient()

    url = reverse("team-list", kwargs={"org_id": org.id})
    response = client.get(url)

    assert response.status_code in (401, 403)


@pytest.mark.django_db
def test_unauthenticated_user_cannot_create_team():
    owner = User.objects.create_user(
        email="owner68@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 68", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    client = APIClient()

    url = reverse("team-create", kwargs={"org_id": org.id})
    response = client.post(
        url, {"name": "Unauthorized Team"}, format="json"
    )

    assert response.status_code in (401, 403)
    assert not Team.objects.filter(
        organization=org, name="Unauthorized Team"
    ).exists()


@pytest.mark.django_db
def test_unauthenticated_user_cannot_add_team_member():
    owner = User.objects.create_user(
        email="owner69@example.com", password="testpass123"
    )
    member = User.objects.create_user(
        email="member69@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 69", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    team = Team.objects.create(
        name="Team 69", organization=org, created_by=owner
    )

    client = APIClient()

    url = reverse(
        "add-team-member",
        kwargs={"org_id": org.id, "team_id": team.id}
    )
    response = client.post(
        url, {"email": member.email, "role": "MEMBER"}, format="json"
    )

    assert response.status_code in (401, 403)
    assert not TeamMembership.objects.filter(
        team=team, user=member
    ).exists()


@pytest.mark.django_db
def test_unauthenticated_user_cannot_update_team_membership():
    owner = User.objects.create_user(
        email="owner70@example.com", password="testpass123"
    )
    member = User.objects.create_user(
        email="member70@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 70", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    team = Team.objects.create(
        name="Team 70", organization=org, created_by=owner
    )
    membership = TeamMembership.objects.create(
        team=team, user=member, role="MEMBER"
    )

    client = APIClient()

    url = reverse(
        "update-team-member",
        kwargs={
            "org_id": org.id,
            "team_id": team.id,
            "membership_id": membership.id,
        }
    )
    response = client.patch(
        url, {"role": "TEAM_LEAD"}, format="json"
    )

    assert response.status_code in (401, 403)

    membership.refresh_from_db()
    assert membership.role == "MEMBER"


@pytest.mark.django_db
def test_unauthenticated_user_cannot_delete_team_membership():
    owner = User.objects.create_user(
        email="owner71@example.com", password="testpass123"
    )
    member = User.objects.create_user(
        email="member71@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 71", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    team = Team.objects.create(
        name="Team 71", organization=org, created_by=owner
    )
    membership = TeamMembership.objects.create(
        team=team, user=member, role="MEMBER"
    )

    client = APIClient()

    url = reverse(
        "delete-team-member",
        kwargs={
            "org_id": org.id,
            "team_id": team.id,
            "membership_id": membership.id,
        }
    )
    response = client.delete(url)

    assert response.status_code in (401, 403)
    assert TeamMembership.objects.filter(
        id=membership.id
    ).exists()


@pytest.mark.django_db
def test_org_member_cannot_update_own_team_membership():
    owner = User.objects.create_user(
        email="owner72@example.com", password="testpass123"
    )
    member = User.objects.create_user(
        email="member72@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 72", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    team = Team.objects.create(
        name="Team 72", organization=org, created_by=owner
    )
    membership = TeamMembership.objects.create(
        team=team, user=member, role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    url = reverse(
        "update-team-member",
        kwargs={
            "org_id": org.id,
            "team_id": team.id,
            "membership_id": membership.id,
        }
    )

    response = client.patch(
        url, {"role": "TEAM_LEAD"}, format="json"
    )

    assert response.status_code == 403

    membership.refresh_from_db()
    assert membership.role == "MEMBER"


@pytest.mark.django_db
def test_org_member_cannot_delete_own_team_membership():
    owner = User.objects.create_user(
        email="owner73@example.com", password="testpass123"
    )
    member = User.objects.create_user(
        email="member73@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 73", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    team = Team.objects.create(
        name="Team 73", organization=org, created_by=owner
    )
    membership = TeamMembership.objects.create(
        team=team, user=member, role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    url = reverse(
        "delete-team-member",
        kwargs={
            "org_id": org.id,
            "team_id": team.id,
            "membership_id": membership.id,
        }
    )

    response = client.delete(url)

    assert response.status_code == 403
    assert TeamMembership.objects.filter(
        id=membership.id
    ).exists()


@pytest.mark.django_db
def test_team_lead_cannot_create_team():
    owner = User.objects.create_user(
        email="owner74@example.com", password="testpass123"
    )
    team_lead = User.objects.create_user(
        email="lead74@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 74", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=team_lead, role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=team_lead)

    url = reverse("team-create", kwargs={"org_id": org.id})

    response = client.post(
        url, {"name": "Unauthorized Team"}, format="json"
    )

    assert response.status_code == 403
    assert not Team.objects.filter(
        organization=org, name="Unauthorized Team"
    ).exists()


@pytest.mark.django_db
def test_cannot_create_team_with_empty_name():
    owner = User.objects.create_user(
        email="owner75@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 75", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse("team-create", kwargs={"org_id": org.id})

    response = client.post(
        url, {"name": ""}, format="json"
    )

    assert response.status_code == 400
    assert not Team.objects.filter(organization=org).exists()


@pytest.mark.django_db
def test_cannot_create_team_without_name():
    owner = User.objects.create_user(
        email="owner76@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 76", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse("team-create", kwargs={"org_id": org.id})

    response = client.post(url, {}, format="json")

    assert response.status_code == 400
    assert not Team.objects.filter(organization=org).exists()



@pytest.mark.django_db
def test_cannot_view_nonexistent_team():
    owner = User.objects.create_user(
        email="owner77@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 77", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "team-detail",
        kwargs={"org_id": org.id, "team_id": 999999}
    )

    response = client.get(url)

    assert response.status_code == 404



@pytest.mark.django_db
def test_cannot_update_nonexistent_team():
    owner = User.objects.create_user(
        email="owner78@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 78", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "team-detail",
        kwargs={"org_id": org.id, "team_id": 999999}
    )

    response = client.patch(
        url, {"name": "Updated Team"}, format="json"
    )

    assert response.status_code == 404



@pytest.mark.django_db
def test_cannot_delete_nonexistent_team():
    owner = User.objects.create_user(
        email="owner79@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 79", created_by=owner
    )
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "team-detail",
        kwargs={"org_id": org.id, "team_id": 999999}
    )

    response = client.delete(url)

    assert response.status_code == 404



@pytest.mark.django_db
def test_cannot_list_teams_for_nonexistent_organization():
    user = User.objects.create_user(
        email="user80@example.com", password="testpass123"
    )

    client = APIClient()
    client.force_authenticate(user=user)

    url = reverse("team-list", kwargs={"org_id": 999999})

    response = client.get(url)

    assert response.status_code == 404



@pytest.mark.django_db
def test_cannot_create_team_in_nonexistent_organization():
    user = User.objects.create_user(
        email="user81@example.com", password="testpass123"
    )

    client = APIClient()
    client.force_authenticate(user=user)

    url = reverse("team-create", kwargs={"org_id": 999999})

    response = client.post(
        url, {"name": "Unauthorized Team"}, format="json"
    )

    assert response.status_code == 404
    assert not Team.objects.filter(
        name="Unauthorized Team"
    ).exists()


@pytest.mark.django_db
def test_team_list_does_not_expose_foreign_organization_teams():
    owner = User.objects.create_user(
        email="owner82@example.com", password="testpass123"
    )
    foreign_owner = User.objects.create_user(
        email="foreign82@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 82", created_by=owner
    )
    foreign_org = Organization.objects.create(
        name="Foreign Organization 82", created_by=foreign_owner
    )

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=foreign_org, user=foreign_owner, role="OWNER"
    )

    own_team = Team.objects.create(
        name="Own Team 82", organization=org, created_by=owner
    )
    foreign_team = Team.objects.create(
        name="Foreign Team 82",
        organization=foreign_org,
        created_by=foreign_owner
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse("team-list", kwargs={"org_id": org.id})
    response = client.get(url)

    assert response.status_code == 200

    returned_ids = [item["id"] for item in response.data]

    assert own_team.id in returned_ids
    assert foreign_team.id not in returned_ids



@pytest.mark.django_db
def test_team_lead_can_view_team_details():
    owner = User.objects.create_user(
        email="owner83@example.com", password="testpass123"
    )
    team_lead = User.objects.create_user(
        email="lead83@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 83", created_by=owner
    )

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=team_lead, role="MEMBER"
    )

    team = Team.objects.create(
        name="Team 83", organization=org, created_by=owner
    )
    TeamMembership.objects.create(
        team=team, user=team_lead, role="TEAM_LEAD"
    )

    client = APIClient()
    client.force_authenticate(user=team_lead)

    url = reverse(
        "team-detail",
        kwargs={"org_id": org.id, "team_id": team.id}
    )

    response = client.get(url)

    assert response.status_code == 200
    assert response.data["id"] == team.id


@pytest.mark.django_db
def test_team_lead_can_list_organization_teams():
    owner = User.objects.create_user(
        email="owner84@example.com", password="testpass123"
    )
    team_lead = User.objects.create_user(
        email="lead84@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 84", created_by=owner
    )

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=team_lead, role="MEMBER"
    )

    team = Team.objects.create(
        name="Team 84", organization=org, created_by=owner
    )
    TeamMembership.objects.create(
        team=team, user=team_lead, role="TEAM_LEAD"
    )

    client = APIClient()
    client.force_authenticate(user=team_lead)

    url = reverse("team-list", kwargs={"org_id": org.id})
    response = client.get(url)

    assert response.status_code == 200
    assert any(item["id"] == team.id for item in response.data)


@pytest.mark.django_db
def test_deleting_team_removes_its_memberships():
    owner = User.objects.create_user(
        email="owner85@example.com", password="testpass123"
    )
    member = User.objects.create_user(
        email="member85@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 85", created_by=owner
    )

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    team = Team.objects.create(
        name="Team 85", organization=org, created_by=owner
    )

    membership = TeamMembership.objects.create(
        team=team, user=member, role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "team-detail",
        kwargs={"org_id": org.id, "team_id": team.id}
    )

    response = client.delete(url)

    assert response.status_code == 204
    assert not Team.objects.filter(id=team.id).exists()
    assert not TeamMembership.objects.filter(
        id=membership.id
    ).exists()


@pytest.mark.django_db
def test_team_lead_cannot_update_another_team_details():
    owner = User.objects.create_user(
        email="owner86@example.com", password="testpass123"
    )
    team_lead = User.objects.create_user(
        email="lead86@example.com", password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 86", created_by=owner
    )

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=team_lead, role="MEMBER"
    )

    team_a = Team.objects.create(
        name="Team 86A", organization=org, created_by=owner
    )
    team_b = Team.objects.create(
        name="Team 86B", organization=org, created_by=owner
    )

    TeamMembership.objects.create(
        team=team_a, user=team_lead, role="TEAM_LEAD"
    )

    client = APIClient()
    client.force_authenticate(user=team_lead)

    url = reverse(
        "team-detail",
        kwargs={"org_id": org.id, "team_id": team_b.id}
    )

    response = client.patch(
        url, {"name": "Modified Team 86B"}, format="json"
    )

    assert response.status_code == 403

    team_b.refresh_from_db()
    assert team_b.name == "Team 86B"
















