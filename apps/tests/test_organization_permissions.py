import pytest
from rest_framework.test import APIClient
from django.urls import reverse

from django.contrib.auth import get_user_model
from apps.organizations.models import Organization, OrganizationMembership


User = get_user_model()


@pytest.mark.django_db
def test_user_cannot_access_another_organizations_details():

    # Create two users
    user_a = User.objects.create_user(
        email="usera@example.com",
        password="testpassword123"
    )

    user_b = User.objects.create_user(
        email="userb@example.com",
        password="testpassword123"
    )

    # Create two organizations
    organization_a = Organization.objects.create(
        name="Organization A",
        created_by=user_a
    )

    organization_b = Organization.objects.create(
        name="Organization B",
        created_by=user_b
    )

    # Create organization memberships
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

    # Authenticate User A
    client = APIClient()
    client.force_authenticate(user=user_a)

    # Attempt to access Organization B
    url = reverse(
        "organization-detail",
        kwargs={"pk": organization_b.id}
    )

    response = client.get(url)

    assert response.status_code == 404

@pytest.mark.django_db
def test_user_cannot_update_another_organizations_details():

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

    client = APIClient()
    client.force_authenticate(user=user_a)

    url = reverse(
        "organization-update",
        kwargs={"pk": organization_b.id}
    )

    response = client.patch(
        url,
        {"name": "Hacked Organization"},
        format="json"
    )

    assert response.status_code == 404

    organization_b.refresh_from_db()

    assert organization_b.name == "Organization B"

@pytest.mark.django_db
def test_user_cannot_delete_another_organizations_details():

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

    client = APIClient()
    client.force_authenticate(user=user_a)

    url = reverse(
        "organization-delete",
        kwargs={"pk": organization_b.id}
    )

    response = client.delete(url)

    assert response.status_code == 404

    assert Organization.objects.filter(
        id=organization_b.id
    ).exists()

@pytest.mark.django_db
def test_user_cannot_view_another_organizations_members():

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

    client = APIClient()
    client.force_authenticate(user=user_a)

    url = reverse(
        "organization-member-list",
        kwargs={"pk": organization_b.id}
    )

    response = client.get(url)

    assert response.status_code == 404

@pytest.mark.django_db
def test_user_cannot_view_another_organizations_member_details():

    user_a = User.objects.create_user(
        email="usera@example.com",
        password="testpassword123"
    )

    user_b = User.objects.create_user(
        email="userb@example.com",
        password="testpassword123"
    )

    member_b = User.objects.create_user(
        email="memberb@example.com",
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

    membership_b = OrganizationMembership.objects.create(
        user=member_b,
        organization=organization_b,
        role=OrganizationMembership.Role.MEMBER
    )

    client = APIClient()
    client.force_authenticate(user=user_a)

    url = reverse(
        "organization-member-detail",
        kwargs={
            "pk": organization_b.id,
            "membership_id": membership_b.id
        }
    )

    response = client.get(url)

    assert response.status_code == 404

@pytest.mark.django_db
def test_organization_member_cannot_delete_organization():

    owner = User.objects.create_user(
        email="owner@example.com",
        password="testpassword123"
    )

    member = User.objects.create_user(
        email="member@example.com",
        password="testpassword123"
    )

    organization = Organization.objects.create(
        name="Organization A",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role=OrganizationMembership.Role.OWNER
    )

    OrganizationMembership.objects.create(
        user=member,
        organization=organization,
        role=OrganizationMembership.Role.MEMBER
    )

    client = APIClient()
    client.force_authenticate(user=member)

    url = reverse(
        "organization-delete",
        kwargs={"pk": organization.id}
    )

    response = client.delete(url)

    assert response.status_code == 403
    assert Organization.objects.filter(id=organization.id).exists()

@pytest.mark.django_db
def test_organization_admin_cannot_delete_organization():

    owner = User.objects.create_user(
        email="owner@example.com",
        password="testpassword123"
    )

    admin = User.objects.create_user(
        email="admin@example.com",
        password="testpassword123"
    )

    organization = Organization.objects.create(
        name="Organization A",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role=OrganizationMembership.Role.OWNER
    )

    OrganizationMembership.objects.create(
        user=admin,
        organization=organization,
        role=OrganizationMembership.Role.ADMIN
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    url = reverse(
        "organization-delete",
        kwargs={"pk": organization.id}
    )

    response = client.delete(url)

    assert response.status_code == 403
    assert Organization.objects.filter(id=organization.id).exists()

@pytest.mark.django_db
def test_organization_admin_cannot_modify_another_admin():

    owner = User.objects.create_user(
        email="owner@example.com",
        password="testpassword123"
    )

    admin_a = User.objects.create_user(
        email="admina@example.com",
        password="testpassword123"
    )

    admin_b = User.objects.create_user(
        email="adminb@example.com",
        password="testpassword123"
    )

    organization = Organization.objects.create(
        name="Organization A",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role=OrganizationMembership.Role.OWNER
    )

    OrganizationMembership.objects.create(
        user=admin_a,
        organization=organization,
        role=OrganizationMembership.Role.ADMIN
    )

    membership_b = OrganizationMembership.objects.create(
        user=admin_b,
        organization=organization,
        role=OrganizationMembership.Role.ADMIN
    )

    client = APIClient()
    client.force_authenticate(user=admin_a)

    url = reverse(
        "organization-member-detail",
        kwargs={
            "pk": organization.id,
            "membership_id": membership_b.id
        }
    )

    response = client.patch(url, {"role": "MEMBER"}, format="json")

    assert response.status_code == 403

    membership_b.refresh_from_db()
    assert membership_b.role == OrganizationMembership.Role.ADMIN

@pytest.mark.django_db
def test_organization_admin_cannot_modify_own_membership():

    owner = User.objects.create_user(
        email="owner@example.com",
        password="testpassword123"
    )

    admin = User.objects.create_user(
        email="admin@example.com",
        password="testpassword123"
    )

    organization = Organization.objects.create(
        name="Organization A",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role=OrganizationMembership.Role.OWNER
    )

    admin_membership = OrganizationMembership.objects.create(
        user=admin,
        organization=organization,
        role=OrganizationMembership.Role.ADMIN
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    url = reverse(
        "organization-member-detail",
        kwargs={
            "pk": organization.id,
            "membership_id": admin_membership.id
        }
    )

    response = client.patch(url, {"role": "MEMBER"}, format="json")

    assert response.status_code == 403

    admin_membership.refresh_from_db()
    assert admin_membership.role == OrganizationMembership.Role.ADMIN

@pytest.mark.django_db
def test_organization_member_cannot_modify_another_member():

    owner = User.objects.create_user(
        email="owner@example.com",
        password="testpassword123"
    )

    member_a = User.objects.create_user(
        email="membera@example.com",
        password="testpassword123"
    )

    member_b = User.objects.create_user(
        email="memberb@example.com",
        password="testpassword123"
    )

    organization = Organization.objects.create(
        name="Organization A",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role=OrganizationMembership.Role.OWNER
    )

    OrganizationMembership.objects.create(
        user=member_a,
        organization=organization,
        role=OrganizationMembership.Role.MEMBER
    )

    membership_b = OrganizationMembership.objects.create(
        user=member_b,
        organization=organization,
        role=OrganizationMembership.Role.MEMBER
    )

    client = APIClient()
    client.force_authenticate(user=member_a)

    url = reverse(
        "organization-member-detail",
        kwargs={
            "pk": organization.id,
            "membership_id": membership_b.id
        }
    )

    response = client.patch(url, {"role": "ADMIN"}, format="json")

    assert response.status_code == 403

    membership_b.refresh_from_db()
    assert membership_b.role == OrganizationMembership.Role.MEMBER

@pytest.mark.django_db
def test_organization_member_cannot_delete_another_member():

    owner = User.objects.create_user(
        email="owner@example.com",
        password="testpassword123"
    )

    member_a = User.objects.create_user(
        email="membera@example.com",
        password="testpassword123"
    )

    member_b = User.objects.create_user(
        email="memberb@example.com",
        password="testpassword123"
    )

    organization = Organization.objects.create(
        name="Organization A",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role=OrganizationMembership.Role.OWNER
    )

    OrganizationMembership.objects.create(
        user=member_a,
        organization=organization,
        role=OrganizationMembership.Role.MEMBER
    )

    membership_b = OrganizationMembership.objects.create(
        user=member_b,
        organization=organization,
        role=OrganizationMembership.Role.MEMBER
    )

    client = APIClient()
    client.force_authenticate(user=member_a)

    url = reverse(
        "organization-member-detail",
        kwargs={
            "pk": organization.id,
            "membership_id": membership_b.id
        }
    )

    response = client.delete(url)

    assert response.status_code == 403
    assert OrganizationMembership.objects.filter(
        id=membership_b.id
    ).exists()

@pytest.mark.django_db
def test_organization_admin_cannot_delete_owner_membership():

    owner = User.objects.create_user(
        email="owner@example.com",
        password="testpassword123"
    )

    admin = User.objects.create_user(
        email="admin@example.com",
        password="testpassword123"
    )

    organization = Organization.objects.create(
        name="Organization A",
        created_by=owner
    )

    owner_membership = OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role=OrganizationMembership.Role.OWNER
    )

    OrganizationMembership.objects.create(
        user=admin,
        organization=organization,
        role=OrganizationMembership.Role.ADMIN
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    url = reverse(
        "organization-member-detail",
        kwargs={
            "pk": organization.id,
            "membership_id": owner_membership.id
        }
    )

    response = client.delete(url)

    assert response.status_code == 403

    assert OrganizationMembership.objects.filter(
        id=owner_membership.id
    ).exists()

@pytest.mark.django_db
def test_organization_member_cannot_add_new_members():

    owner = User.objects.create_user(
        email="owner@example.com",
        password="testpassword123"
    )

    member = User.objects.create_user(
        email="member@example.com",
        password="testpassword123"
    )

    new_user = User.objects.create_user(
        email="newuser@example.com",
        password="testpassword123"
    )

    organization = Organization.objects.create(
        name="Organization A",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role=OrganizationMembership.Role.OWNER
    )

    OrganizationMembership.objects.create(
        user=member,
        organization=organization,
        role=OrganizationMembership.Role.MEMBER
    )

    client = APIClient()
    client.force_authenticate(user=member)

    url = reverse(
        "add-organization-member",
        kwargs={"pk": organization.id}
    )

    response = client.post(
        url,
        {
            "email": new_user.email,
            "role": "MEMBER"
        },
        format="json"
    )

    assert response.status_code == 403

    assert not OrganizationMembership.objects.filter(
        user=new_user,
        organization=organization
    ).exists()

@pytest.mark.django_db
def test_organization_admin_cannot_add_another_admin():

    owner = User.objects.create_user(
        email="owner@example.com",
        password="testpassword123"
    )

    admin = User.objects.create_user(
        email="admin@example.com",
        password="testpassword123"
    )

    new_user = User.objects.create_user(
        email="newuser@example.com",
        password="testpassword123"
    )

    organization = Organization.objects.create(
        name="Organization A",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role=OrganizationMembership.Role.OWNER
    )

    OrganizationMembership.objects.create(
        user=admin,
        organization=organization,
        role=OrganizationMembership.Role.ADMIN
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    url = reverse(
        "add-organization-member",
        kwargs={"pk": organization.id}
    )

    response = client.post(
        url,
        {
            "email": new_user.email,
            "role": "ADMIN"
        },
        format="json"
    )

    assert response.status_code == 403

    assert not OrganizationMembership.objects.filter(
        user=new_user,
        organization=organization
    ).exists()

@pytest.mark.django_db
def test_organization_admin_can_add_regular_member():

    owner = User.objects.create_user(
        email="owner@example.com",
        password="testpassword123"
    )

    admin = User.objects.create_user(
        email="admin@example.com",
        password="testpassword123"
    )

    new_user = User.objects.create_user(
        email="newuser@example.com",
        password="testpassword123"
    )

    organization = Organization.objects.create(
        name="Organization A",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role=OrganizationMembership.Role.OWNER
    )

    OrganizationMembership.objects.create(
        user=admin,
        organization=organization,
        role=OrganizationMembership.Role.ADMIN
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    url = reverse(
        "add-organization-member",
        kwargs={"pk": organization.id}
    )

    response = client.post(
        url,
        {
            "email": new_user.email,
            "role": "MEMBER"
        },
        format="json"
    )

    assert response.status_code == 201

    assert OrganizationMembership.objects.filter(
        user=new_user,
        organization=organization,
        role=OrganizationMembership.Role.MEMBER
    ).exists()

@pytest.mark.django_db
def test_organization_owner_can_add_admin():

    owner = User.objects.create_user(
        email="owner@example.com",
        password="testpassword123"
    )

    new_admin = User.objects.create_user(
        email="newadmin@example.com",
        password="testpassword123"
    )

    organization = Organization.objects.create(
        name="Organization A",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role=OrganizationMembership.Role.OWNER
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "add-organization-member",
        kwargs={"pk": organization.id}
    )

    response = client.post(
        url,
        {
            "email": new_admin.email,
            "role": "ADMIN"
        },
        format="json"
    )

    assert response.status_code == 201

    assert OrganizationMembership.objects.filter(
        user=new_admin,
        organization=organization,
        role=OrganizationMembership.Role.ADMIN
    ).exists()

@pytest.mark.django_db
def test_organization_owner_can_promote_member_to_admin():

    owner = User.objects.create_user(
        email="owner@example.com",
        password="testpassword123"
    )

    member = User.objects.create_user(
        email="member@example.com",
        password="testpassword123"
    )

    organization = Organization.objects.create(
        name="Organization A",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role=OrganizationMembership.Role.OWNER
    )

    member_membership = OrganizationMembership.objects.create(
        user=member,
        organization=organization,
        role=OrganizationMembership.Role.MEMBER
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "organization-member-detail",
        kwargs={
            "pk": organization.id,
            "membership_id": member_membership.id
        }
    )

    response = client.patch(
        url,
        {"role": "ADMIN"},
        format="json"
    )

    assert response.status_code == 200

    member_membership.refresh_from_db()
    assert member_membership.role == OrganizationMembership.Role.ADMIN

@pytest.mark.django_db
def test_organization_owner_can_delete_member():

    owner = User.objects.create_user(
        email="owner@example.com",
        password="testpassword123"
    )

    member = User.objects.create_user(
        email="member@example.com",
        password="testpassword123"
    )

    organization = Organization.objects.create(
        name="Organization A",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role=OrganizationMembership.Role.OWNER
    )

    member_membership = OrganizationMembership.objects.create(
        user=member,
        organization=organization,
        role=OrganizationMembership.Role.MEMBER
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "organization-member-detail",
        kwargs={
            "pk": organization.id,
            "membership_id": member_membership.id
        }
    )

    response = client.delete(url)

    assert response.status_code == 204

    assert not OrganizationMembership.objects.filter(
        id=member_membership.id
    ).exists()

@pytest.mark.django_db
def test_organization_owner_cannot_delete_own_membership():

    owner = User.objects.create_user(
        email="owner@example.com",
        password="testpassword123"
    )

    organization = Organization.objects.create(
        name="Organization A",
        created_by=owner
    )

    owner_membership = OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role=OrganizationMembership.Role.OWNER
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "organization-member-detail",
        kwargs={
            "pk": organization.id,
            "membership_id": owner_membership.id
        }
    )

    response = client.delete(url)

    assert response.status_code == 403

    assert OrganizationMembership.objects.filter(
        id=owner_membership.id
    ).exists()

@pytest.mark.django_db
def test_organization_admin_can_delete_regular_member():

    owner = User.objects.create_user(
        email="owner@example.com",
        password="testpassword123"
    )

    admin = User.objects.create_user(
        email="admin@example.com",
        password="testpassword123"
    )

    member = User.objects.create_user(
        email="member@example.com",
        password="testpassword123"
    )

    organization = Organization.objects.create(
        name="Organization A",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role=OrganizationMembership.Role.OWNER
    )

    OrganizationMembership.objects.create(
        user=admin,
        organization=organization,
        role=OrganizationMembership.Role.ADMIN
    )

    member_membership = OrganizationMembership.objects.create(
        user=member,
        organization=organization,
        role=OrganizationMembership.Role.MEMBER
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    url = reverse(
        "organization-member-detail",
        kwargs={
            "pk": organization.id,
            "membership_id": member_membership.id
        }
    )

    response = client.delete(url)

    assert response.status_code == 204

    assert not OrganizationMembership.objects.filter(
        id=member_membership.id
    ).exists()

@pytest.mark.django_db
def test_organization_owner_can_view_own_members():

    owner = User.objects.create_user(
        email="owner@example.com",
        password="testpassword123"
    )

    member = User.objects.create_user(
        email="member@example.com",
        password="testpassword123"
    )

    organization = Organization.objects.create(
        name="Organization A",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role=OrganizationMembership.Role.OWNER
    )

    OrganizationMembership.objects.create(
        user=member,
        organization=organization,
        role=OrganizationMembership.Role.MEMBER
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse(
        "organization-member-list",
        kwargs={"pk": organization.id}
    )

    response = client.get(url)

    assert response.status_code == 200

@pytest.mark.django_db
def test_organization_admin_can_view_own_members():

    owner = User.objects.create_user(
        email="owner@example.com",
        password="testpassword123"
    )

    admin = User.objects.create_user(
        email="admin@example.com",
        password="testpassword123"
    )

    organization = Organization.objects.create(
        name="Organization A",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role=OrganizationMembership.Role.OWNER
    )

    OrganizationMembership.objects.create(
        user=admin,
        organization=organization,
        role=OrganizationMembership.Role.ADMIN
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    url = reverse(
        "organization-member-list",
        kwargs={"pk": organization.id}
    )

    response = client.get(url)

    assert response.status_code == 200

@pytest.mark.django_db
def test_organization_member_can_view_own_members():

    owner = User.objects.create_user(
        email="owner@example.com",
        password="testpassword123"
    )

    member = User.objects.create_user(
        email="member@example.com",
        password="testpassword123"
    )

    organization = Organization.objects.create(
        name="Organization A",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role=OrganizationMembership.Role.OWNER
    )

    OrganizationMembership.objects.create(
        user=member,
        organization=organization,
        role=OrganizationMembership.Role.MEMBER
    )

    client = APIClient()
    client.force_authenticate(user=member)

    url = reverse(
        "organization-member-list",
        kwargs={"pk": organization.id}
    )

    response = client.get(url)

    assert response.status_code == 200

@pytest.mark.django_db
def test_organization_member_cannot_modify_own_membership():

    owner = User.objects.create_user(
        email="owner@example.com",
        password="testpassword123"
    )

    member = User.objects.create_user(
        email="member@example.com",
        password="testpassword123"
    )

    organization = Organization.objects.create(
        name="Organization A",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner,
        organization=organization,
        role=OrganizationMembership.Role.OWNER
    )

    member_membership = OrganizationMembership.objects.create(
        user=member,
        organization=organization,
        role=OrganizationMembership.Role.MEMBER
    )

    client = APIClient()
    client.force_authenticate(user=member)

    url = reverse(
        "organization-member-detail",
        kwargs={
            "pk": organization.id,
            "membership_id": member_membership.id
        }
    )

    response = client.patch(
        url,
        {"role": "ADMIN"},
        format="json"
    )

    assert response.status_code == 403

    member_membership.refresh_from_db()
    assert member_membership.role == OrganizationMembership.Role.MEMBER

@pytest.mark.django_db
def test_organization_admin_cannot_delete_another_admin():

    owner = User.objects.create_user(email="owner@example.com", password="test123")
    admin_a = User.objects.create_user(email="admina@example.com", password="test123")
    admin_b = User.objects.create_user(email="adminb@example.com", password="test123")

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )

    OrganizationMembership.objects.create(
        user=admin_a, organization=organization, role="ADMIN"
    )

    membership_b = OrganizationMembership.objects.create(
        user=admin_b, organization=organization, role="ADMIN"
    )

    client = APIClient()
    client.force_authenticate(user=admin_a)

    url = reverse(
        "organization-member-detail",
        kwargs={"pk": organization.id, "membership_id": membership_b.id}
    )

    response = client.delete(url)

    assert response.status_code == 403
    assert OrganizationMembership.objects.filter(id=membership_b.id).exists()


@pytest.mark.django_db
def test_organization_admin_cannot_modify_owner_role():

    owner = User.objects.create_user(email="owner@example.com", password="test123")
    admin = User.objects.create_user(email="admin@example.com", password="test123")

    organization = Organization.objects.create(
        name="Organization A", created_by=owner
    )

    owner_membership = OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )

    OrganizationMembership.objects.create(
        user=admin, organization=organization, role="ADMIN"
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    url = reverse(
        "organization-member-detail",
        kwargs={"pk": organization.id, "membership_id": owner_membership.id}
    )

    response = client.patch(url, {"role": "MEMBER"}, format="json")

    assert response.status_code == 403

    owner_membership.refresh_from_db()
    assert owner_membership.role == "OWNER"

@pytest.mark.django_db
def test_user_cannot_modify_another_organizations_member():

    user_a = User.objects.create_user(email="usera@example.com", password="test123")
    owner_b = User.objects.create_user(email="ownerb@example.com", password="test123")
    member_b = User.objects.create_user(email="memberb@example.com", password="test123")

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

    membership_b = OrganizationMembership.objects.create(
        user=member_b, organization=organization_b, role="MEMBER"
    )

    client = APIClient()
    client.force_authenticate(user=user_a)

    url = reverse(
        "organization-member-detail",
        kwargs={"pk": organization_b.id, "membership_id": membership_b.id}
    )

    response = client.patch(url, {"role": "ADMIN"}, format="json")

    assert response.status_code == 404

    membership_b.refresh_from_db()
    assert membership_b.role == "MEMBER"

@pytest.mark.django_db
def test_unauthenticated_user_cannot_access_organization_details():

    owner = User.objects.create_user(
        email="owner@example.com",
        password="test123"
    )

    organization = Organization.objects.create(
        name="Organization A",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        user=owner, organization=organization, role="OWNER"
    )

    client = APIClient()

    url = reverse(
        "organization-detail",
        kwargs={"pk": organization.id}
    )

    response = client.get(url)

    assert response.status_code in [401, 403]


































