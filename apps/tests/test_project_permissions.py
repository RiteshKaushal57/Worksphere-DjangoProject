import pytest
from rest_framework.test import APIClient
from django.urls import reverse
from django.contrib.auth import get_user_model

from apps.organizations.models import Organization, OrganizationMembership
from apps.projects.models import Project, ProjectMembership
from apps.teams.models import Team
User = get_user_model()

pytestmark = pytest.mark.django_db
# 1. Organization ADMIN can create a project

@pytest.mark.django_db
def test_org_admin_can_create_project():
    admin = User.objects.create_user(
        email="admin1@example.com",
        password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 1",
        created_by=admin
    )

    OrganizationMembership.objects.create(
        organization=org,
        user=admin,
        role="ADMIN"
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    url = reverse("project-create", kwargs={"org_id": org.id})

    response = client.post(
        url,
        {
            "name": "Project One",
            "project_key": "PRJ1",
            "description": "First project"
        },
        format="json"
    )

    assert response.status_code == 201

    project = Project.objects.get(
        organization=org,
        project_key="PRJ1"
    )

    assert project.created_by == admin


# 2. Organization MEMBER cannot create a project

@pytest.mark.django_db
def test_org_member_cannot_create_project():
    owner = User.objects.create_user(
        email="owner2@example.com",
        password="testpass123"
    )
    member = User.objects.create_user(
        email="member2@example.com",
        password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 2",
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

    client = APIClient()
    client.force_authenticate(user=member)

    url = reverse("project-create", kwargs={"org_id": org.id})

    response = client.post(
        url,
        {
            "name": "Unauthorized Project",
            "project_key": "UP2"
        },
        format="json"
    )

    assert response.status_code == 403

    assert not Project.objects.filter(
        organization=org,
        project_key="UP2"
    ).exists()


# 3. Project creator automatically becomes PROJECT MANAGER

@pytest.mark.django_db
def test_project_creator_automatically_becomes_manager():
    owner = User.objects.create_user(
        email="owner3@example.com",
        password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 3",
        created_by=owner
    )

    OrganizationMembership.objects.create(
        organization=org,
        user=owner,
        role="OWNER"
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    url = reverse("project-create", kwargs={"org_id": org.id})

    response = client.post(
        url,
        {
            "name": "Project Three",
            "project_key": "PRJ3"
        },
        format="json"
    )

    assert response.status_code == 201

    project = Project.objects.get(
        organization=org,
        project_key="PRJ3"
    )

    assert ProjectMembership.objects.filter(
        project=project,
        user=owner,
        role="MANAGER"
    ).exists()


# 4. Organization MEMBER cannot view a project without project membership

@pytest.mark.django_db
def test_org_member_cannot_view_project_without_membership():
    owner = User.objects.create_user(
        email="owner4@example.com",
        password="testpass123"
    )
    member = User.objects.create_user(
        email="member4@example.com",
        password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 4",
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

    project = Project.objects.create(
        organization=org,
        name="Private Project",
        project_key="PRJ4",
        created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=member)

    url = reverse(
        "project-detail",
        kwargs={
            "org_id": org.id,
            "project_id": project.id
        }
    )

    response = client.get(url)

    assert response.status_code == 403


# 5. Project MEMBER can view their assigned project

@pytest.mark.django_db
def test_project_member_can_view_assigned_project():
    owner = User.objects.create_user(
        email="owner5@example.com",
        password="testpass123"
    )
    member = User.objects.create_user(
        email="member5@example.com",
        password="testpass123"
    )

    org = Organization.objects.create(
        name="Organization 5",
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

    project = Project.objects.create(
        organization=org,
        name="Shared Project",
        project_key="PRJ5",
        created_by=owner
    )

    ProjectMembership.objects.create(
        project=project,
        user=owner,
        role="MANAGER",
        added_by=owner
    )

    ProjectMembership.objects.create(
        project=project,
        user=member,
        role="MEMBER",
        added_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=member)

    url = reverse(
        "project-detail",
        kwargs={
            "org_id": org.id,
            "project_id": project.id
        }
    )

    response = client.get(url)

    assert response.status_code == 200
    assert response.data["id"] == project.id

def test_org_owner_can_list_all_organization_projects():
    owner = User.objects.create_user(email="owner6@test.com", password="pass123")
    org = Organization.objects.create(name="Org 6", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    project_one = Project.objects.create(
        organization=org,
        name="Project One",
        project_key="PROJ1",
        created_by=owner,
    )
    project_two = Project.objects.create(
        organization=org,
        name="Project Two",
        project_key="PROJ2",
        created_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.get(
        reverse("project-list", kwargs={"org_id": org.id})
    )

    assert response.status_code == 200

    returned_ids = [item["id"] for item in response.data["results"]]
    assert project_one.id in returned_ids
    assert project_two.id in returned_ids


def test_regular_member_only_sees_projects_they_belong_to():
    owner = User.objects.create_user(email="owner7@test.com", password="pass123")
    member = User.objects.create_user(email="member7@test.com", password="pass123")

    org = Organization.objects.create(name="Org 7", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    assigned_project = Project.objects.create(
        organization=org,
        name="Assigned Project",
        project_key="ASSIGN",
        created_by=owner,
    )
    unassigned_project = Project.objects.create(
        organization=org,
        name="Unassigned Project",
        project_key="UNASSIGN",
        created_by=owner,
    )

    ProjectMembership.objects.create(
        project=assigned_project,
        user=member,
        role="MEMBER",
        added_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse("project-list", kwargs={"org_id": org.id})
    )

    assert response.status_code == 200

    returned_ids = [item["id"] for item in response.data["results"]]
    assert assigned_project.id in returned_ids
    assert unassigned_project.id not in returned_ids


def test_user_from_another_organization_cannot_list_projects():
    owner = User.objects.create_user(email="owner8@test.com", password="pass123")
    outsider = User.objects.create_user(email="outsider8@test.com", password="pass123")

    org = Organization.objects.create(name="Org 8", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    client = APIClient()
    client.force_authenticate(user=outsider)

    response = client.get(
        reverse("project-list", kwargs={"org_id": org.id})
    )

    assert response.status_code == 403


def test_project_manager_can_update_assigned_project():
    owner = User.objects.create_user(email="owner9@test.com", password="pass123")
    manager = User.objects.create_user(email="manager9@test.com", password="pass123")

    org = Organization.objects.create(name="Org 9", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org,
        name="Original Project",
        project_key="UPDATE",
        created_by=owner,
    )

    ProjectMembership.objects.create(
        project=project,
        user=manager,
        role="MANAGER",
        added_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.patch(
        reverse(
            "project-update",
            kwargs={"org_id": org.id, "project_id": project.id},
        ),
        {"name": "Updated Project"},
        format="json",
    )

    assert response.status_code == 200

    project.refresh_from_db()
    assert project.name == "Updated Project"


def test_project_member_cannot_update_project():
    owner = User.objects.create_user(email="owner10@test.com", password="pass123")
    member = User.objects.create_user(email="member10@test.com", password="pass123")

    org = Organization.objects.create(name="Org 10", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org,
        name="Original Project",
        project_key="NOUPDATE",
        created_by=owner,
    )

    ProjectMembership.objects.create(
        project=project,
        user=member,
        role="MEMBER",
        added_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.patch(
        reverse(
            "project-update",
            kwargs={"org_id": org.id, "project_id": project.id},
        ),
        {"name": "Unauthorized Change"},
        format="json",
    )

    assert response.status_code == 403

    project.refresh_from_db()
    assert project.name == "Original Project"


def test_project_manager_can_archive_assigned_project():
    owner = User.objects.create_user(email="owner11@test.com", password="pass123")
    manager = User.objects.create_user(email="manager11@test.com", password="pass123")

    org = Organization.objects.create(name="Org 11", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org,
        name="Archive Project",
        project_key="ARCH11",
        created_by=owner,
    )

    ProjectMembership.objects.create(
        project=project,
        user=manager,
        role="MANAGER",
        added_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.post(
        reverse(
            "project-archive",
            kwargs={"org_id": org.id, "project_id": project.id},
        )
    )

    assert response.status_code == 200

    project.refresh_from_db()
    assert project.status == Project.Status.ARCHIVED


def test_regular_project_member_cannot_archive_project():
    owner = User.objects.create_user(email="owner12@test.com", password="pass123")
    member = User.objects.create_user(email="member12@test.com", password="pass123")

    org = Organization.objects.create(name="Org 12", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org,
        name="Protected Project",
        project_key="ARCH12",
        created_by=owner,
    )

    ProjectMembership.objects.create(
        project=project,
        user=member,
        role="MEMBER",
        added_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse(
            "project-archive",
            kwargs={"org_id": org.id, "project_id": project.id},
        )
    )

    assert response.status_code == 403

    project.refresh_from_db()
    assert project.status != Project.Status.ARCHIVED


def test_project_manager_cannot_archive_another_projects_project():
    owner = User.objects.create_user(email="owner13@test.com", password="pass123")
    manager = User.objects.create_user(email="manager13@test.com", password="pass123")

    org = Organization.objects.create(name="Org 13", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager, role="MEMBER"
    )

    project_one = Project.objects.create(
        organization=org,
        name="Managed Project",
        project_key="MAN13",
        created_by=owner,
    )
    project_two = Project.objects.create(
        organization=org,
        name="Other Project",
        project_key="OTHER13",
        created_by=owner,
    )

    ProjectMembership.objects.create(
        project=project_one,
        user=manager,
        role="MANAGER",
        added_by=owner,
    )
    ProjectMembership.objects.create(
        project=project_two,
        user=manager,
        role="MEMBER",
        added_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.post(
        reverse(
            "project-archive",
            kwargs={"org_id": org.id, "project_id": project_two.id},
        )
    )

    assert response.status_code == 403

    project_two.refresh_from_db()
    assert project_two.status != Project.Status.ARCHIVED


def test_user_cannot_access_project_from_another_organization_by_id():
    owner_a = User.objects.create_user(
        email="owner14a@test.com",
        password="pass123"
    )
    owner_b = User.objects.create_user(
        email="owner14b@test.com",
        password="pass123"
    )
    member_a = User.objects.create_user(
        email="member14@test.com",
        password="pass123"
    )

    org_a = Organization.objects.create(
        name="Org 14 A",
        created_by=owner_a
    )
    org_b = Organization.objects.create(
        name="Org 14 B",
        created_by=owner_b
    )

    OrganizationMembership.objects.create(
        organization=org_a,
        user=owner_a,
        role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org_a,
        user=member_a,
        role="MEMBER"
    )
    OrganizationMembership.objects.create(
        organization=org_b,
        user=owner_b,
        role="OWNER"
    )

    foreign_project = Project.objects.create(
        organization=org_b,
        name="Foreign Project",
        project_key="FOREIGN14",
        created_by=owner_b
    )

    client = APIClient()
    client.force_authenticate(user=member_a)

    response = client.get(
        reverse(
            "project-detail",
            kwargs={
                "org_id": org_a.id,
                "project_id": foreign_project.id
            }
        )
    )

    assert response.status_code == 403


def test_org_admin_can_archive_project():
    owner = User.objects.create_user(email="owner15@test.com", password="pass123")
    admin = User.objects.create_user(email="admin15@test.com", password="pass123")

    org = Organization.objects.create(name="Org 15", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=admin, role="ADMIN"
    )

    project = Project.objects.create(
        organization=org,
        name="Admin Archive Project",
        project_key="ADMIN15",
        created_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    response = client.post(
        reverse(
            "project-archive",
            kwargs={"org_id": org.id, "project_id": project.id},
        )
    )

    assert response.status_code == 200

    project.refresh_from_db()
    assert project.status == Project.Status.ARCHIVED


def test_project_manager_can_add_organization_member_to_project():
    owner = User.objects.create_user(email="owner16@test.com", password="pass123")
    manager = User.objects.create_user(email="manager16@test.com", password="pass123")
    new_member = User.objects.create_user(email="member16@test.com", password="pass123")

    org = Organization.objects.create(name="Org 16", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager, role="MEMBER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=new_member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org,
        name="Membership Project",
        project_key="MEM16",
        created_by=owner,
    )

    ProjectMembership.objects.create(
        project=project,
        user=manager,
        role="MANAGER",
        added_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.post(
        reverse(
            "add-project-member",
            kwargs={"org_id": org.id, "project_id": project.id},
        ),
        {"user": new_member.id, "role": "MEMBER"},
        format="json",
    )

    assert response.status_code == 201
    assert ProjectMembership.objects.filter(
        project=project, user=new_member
    ).exists()


def test_project_member_cannot_add_another_member():
    owner = User.objects.create_user(email="owner17@test.com", password="pass123")
    member = User.objects.create_user(email="member17@test.com", password="pass123")
    new_member = User.objects.create_user(email="newmember17@test.com", password="pass123")

    org = Organization.objects.create(name="Org 17", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=new_member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org,
        name="Restricted Membership Project",
        project_key="MEM17",
        created_by=owner,
    )

    ProjectMembership.objects.create(
        project=project,
        user=member,
        role="MEMBER",
        added_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse(
            "add-project-member",
            kwargs={"org_id": org.id, "project_id": project.id},
        ),
        {"user": new_member.id, "role": "MEMBER"},
        format="json",
    )

    assert response.status_code == 403
    assert not ProjectMembership.objects.filter(
        project=project, user=new_member
    ).exists()


def test_project_member_can_view_project_membership_list():
    owner = User.objects.create_user(email="owner18@test.com", password="pass123")
    member = User.objects.create_user(email="member18@test.com", password="pass123")

    org = Organization.objects.create(name="Org 18", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org,
        name="Member List Project",
        project_key="LIST18",
        created_by=owner,
    )

    ProjectMembership.objects.create(
        project=project,
        user=member,
        role="MEMBER",
        added_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse(
            "project-member-list",
            kwargs={"org_id": org.id, "project_id": project.id},
        )
    )

    assert response.status_code == 200


def test_organization_member_without_project_access_cannot_view_project_members():
    owner = User.objects.create_user(email="owner19@test.com", password="pass123")
    member = User.objects.create_user(email="member19@test.com", password="pass123")

    org = Organization.objects.create(name="Org 19", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org,
        name="Private Member List Project",
        project_key="LIST19",
        created_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse(
            "project-member-list",
            kwargs={"org_id": org.id, "project_id": project.id},
        )
    )

    assert response.status_code == 403


def test_project_manager_can_remove_project_member():
    owner = User.objects.create_user(email="owner20@test.com", password="pass123")
    manager = User.objects.create_user(email="manager20@test.com", password="pass123")
    member = User.objects.create_user(email="member20@test.com", password="pass123")

    org = Organization.objects.create(name="Org 20", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager, role="MEMBER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org,
        name="Remove Member Project",
        project_key="REMOVE20",
        created_by=owner,
    )

    ProjectMembership.objects.create(
        project=project,
        user=manager,
        role="MANAGER",
        added_by=owner,
    )

    target_membership = ProjectMembership.objects.create(
        project=project,
        user=member,
        role="MEMBER",
        added_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.delete(
        reverse(
            "remove-project-member",
            kwargs={
                "org_id": org.id,
                "project_id": project.id,
                "membership_id": target_membership.id,
            },
        )
    )

    assert response.status_code in [200, 204]
    assert not ProjectMembership.objects.filter(
        id=target_membership.id
    ).exists()


def test_project_manager_can_update_project_member_role():
    owner = User.objects.create_user(email="owner21@test.com", password="pass123")
    manager = User.objects.create_user(email="manager21@test.com", password="pass123")
    member = User.objects.create_user(email="member21@test.com", password="pass123")

    org = Organization.objects.create(name="Org 21", created_by=owner)

    OrganizationMembership.objects.create(organization=org, user=owner, role="OWNER")
    OrganizationMembership.objects.create(organization=org, user=manager, role="MEMBER")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org,
        name="Role Update Project",
        project_key="ROLE21",
        created_by=owner,
    )

    ProjectMembership.objects.create(
        project=project, user=manager, role="MANAGER", added_by=owner
    )

    target_membership = ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.patch(
        reverse(
            "update-project-member",
            kwargs={
                "org_id": org.id,
                "project_id": project.id,
                "membership_id": target_membership.id,
            },
        ),
        {"role": "MANAGER"},
        format="json",
    )

    assert response.status_code == 200

    target_membership.refresh_from_db()
    assert target_membership.role == "MANAGER"


def test_regular_project_member_cannot_update_another_member_role():
    owner = User.objects.create_user(email="owner22@test.com", password="pass123")
    member = User.objects.create_user(email="member22@test.com", password="pass123")
    another_member = User.objects.create_user(email="another22@test.com", password="pass123")

    org = Organization.objects.create(name="Org 22", created_by=owner)

    OrganizationMembership.objects.create(organization=org, user=owner, role="OWNER")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")
    OrganizationMembership.objects.create(organization=org, user=another_member, role="MEMBER")

    project = Project.objects.create(
        organization=org,
        name="Protected Role Project",
        project_key="ROLE22",
        created_by=owner,
    )

    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    target_membership = ProjectMembership.objects.create(
        project=project, user=another_member, role="MEMBER", added_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.patch(
        reverse(
            "update-project-member",
            kwargs={
                "org_id": org.id,
                "project_id": project.id,
                "membership_id": target_membership.id,
            },
        ),
        {"role": "MANAGER"},
        format="json",
    )

    assert response.status_code == 403

    target_membership.refresh_from_db()
    assert target_membership.role == "MEMBER"


def test_org_admin_can_add_project_member():
    owner = User.objects.create_user(email="owner23@test.com", password="pass123")
    admin = User.objects.create_user(email="admin23@test.com", password="pass123")
    member = User.objects.create_user(email="member23@test.com", password="pass123")

    org = Organization.objects.create(name="Org 23", created_by=owner)

    OrganizationMembership.objects.create(organization=org, user=owner, role="OWNER")
    OrganizationMembership.objects.create(organization=org, user=admin, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org,
        name="Admin Membership Project",
        project_key="ADMIN23",
        created_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    response = client.post(
        reverse(
            "add-project-member",
            kwargs={"org_id": org.id, "project_id": project.id},
        ),
        {"user": member.id, "role": "MEMBER"},
        format="json",
    )

    assert response.status_code == 201
    assert ProjectMembership.objects.filter(
        project=project, user=member
    ).exists()


def test_project_manager_cannot_update_membership_from_another_project():
    owner = User.objects.create_user(email="owner24@test.com", password="pass123")
    manager = User.objects.create_user(email="manager24@test.com", password="pass123")
    member = User.objects.create_user(email="member24@test.com", password="pass123")

    org = Organization.objects.create(name="Org 24", created_by=owner)

    OrganizationMembership.objects.create(organization=org, user=owner, role="OWNER")
    OrganizationMembership.objects.create(organization=org, user=manager, role="MEMBER")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    managed_project = Project.objects.create(
        organization=org,
        name="Managed Project",
        project_key="MAN24",
        created_by=owner,
    )

    other_project = Project.objects.create(
        organization=org,
        name="Other Project",
        project_key="OTHER24",
        created_by=owner,
    )

    ProjectMembership.objects.create(
        project=managed_project, user=manager, role="MANAGER", added_by=owner
    )

    target_membership = ProjectMembership.objects.create(
        project=other_project, user=member, role="MEMBER", added_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.patch(
        reverse(
            "update-project-member",
            kwargs={
                "org_id": org.id,
                "project_id": managed_project.id,
                "membership_id": target_membership.id,
            },
        ),
        {"role": "MANAGER"},
        format="json",
    )

    assert response.status_code == 404

    target_membership.refresh_from_db()
    assert target_membership.role == "MEMBER"


def test_project_manager_cannot_remove_membership_from_another_project():
    owner = User.objects.create_user(email="owner25@test.com", password="pass123")
    manager = User.objects.create_user(email="manager25@test.com", password="pass123")
    member = User.objects.create_user(email="member25@test.com", password="pass123")

    org = Organization.objects.create(name="Org 25", created_by=owner)

    OrganizationMembership.objects.create(organization=org, user=owner, role="OWNER")
    OrganizationMembership.objects.create(organization=org, user=manager, role="MEMBER")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    managed_project = Project.objects.create(
        organization=org,
        name="Managed Project",
        project_key="MAN25",
        created_by=owner,
    )

    other_project = Project.objects.create(
        organization=org,
        name="Other Project",
        project_key="OTHER25",
        created_by=owner,
    )

    ProjectMembership.objects.create(
        project=managed_project, user=manager, role="MANAGER", added_by=owner
    )

    target_membership = ProjectMembership.objects.create(
        project=other_project, user=member, role="MEMBER", added_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.delete(
        reverse(
            "remove-project-member",
            kwargs={
                "org_id": org.id,
                "project_id": managed_project.id,
                "membership_id": target_membership.id,
            },
        )
    )

    assert response.status_code == 404
    assert ProjectMembership.objects.filter(id=target_membership.id).exists()


def test_cannot_add_user_who_is_not_an_organization_member():
    owner = User.objects.create_user(email="owner26@test.com", password="pass123")
    manager = User.objects.create_user(email="manager26@test.com", password="pass123")
    outsider = User.objects.create_user(email="outsider26@test.com", password="pass123")

    org = Organization.objects.create(name="Org 26", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org,
        name="Membership Validation Project",
        project_key="VALID26",
        created_by=owner,
    )

    ProjectMembership.objects.create(
        project=project, user=manager, role="MANAGER", added_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.post(
        reverse(
            "add-project-member",
            kwargs={"org_id": org.id, "project_id": project.id},
        ),
        {"user": outsider.id, "role": "MEMBER"},
        format="json",
    )

    assert response.status_code == 400
    assert not ProjectMembership.objects.filter(
        project=project, user=outsider
    ).exists()


def test_cannot_add_duplicate_project_membership():
    owner = User.objects.create_user(email="owner27@test.com", password="pass123")
    member = User.objects.create_user(email="member27@test.com", password="pass123")

    org = Organization.objects.create(name="Org 27", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org,
        name="Duplicate Membership Project",
        project_key="DUP27",
        created_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    first_response = client.post(
        reverse(
            "add-project-member",
            kwargs={"org_id": org.id, "project_id": project.id},
        ),
        {"user": member.id, "role": "MEMBER"},
        format="json",
    )

    assert first_response.status_code == 201

    second_response = client.post(
        reverse(
            "add-project-member",
            kwargs={"org_id": org.id, "project_id": project.id},
        ),
        {"user": member.id, "role": "MEMBER"},
        format="json",
    )

    assert second_response.status_code == 400
    assert ProjectMembership.objects.filter(
        project=project, user=member
    ).count() == 1


def test_org_admin_can_update_project_member_role():
    owner = User.objects.create_user(email="owner28@test.com", password="pass123")
    admin = User.objects.create_user(email="admin28@test.com", password="pass123")
    member = User.objects.create_user(email="member28@test.com", password="pass123")

    org = Organization.objects.create(name="Org 28", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=admin, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org,
        name="Admin Role Update Project",
        project_key="ADMIN28",
        created_by=owner,
    )

    target_membership = ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    response = client.patch(
        reverse(
            "update-project-member",
            kwargs={
                "org_id": org.id,
                "project_id": project.id,
                "membership_id": target_membership.id,
            },
        ),
        {"role": "MANAGER"},
        format="json",
    )

    assert response.status_code == 200

    target_membership.refresh_from_db()
    assert target_membership.role == "MANAGER"


def test_org_admin_can_remove_project_member():
    owner = User.objects.create_user(email="owner29@test.com", password="pass123")
    admin = User.objects.create_user(email="admin29@test.com", password="pass123")
    member = User.objects.create_user(email="member29@test.com", password="pass123")

    org = Organization.objects.create(name="Org 29", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=admin, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org,
        name="Admin Remove Project",
        project_key="ADMIN29",
        created_by=owner,
    )

    target_membership = ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    response = client.delete(
        reverse(
            "remove-project-member",
            kwargs={
                "org_id": org.id,
                "project_id": project.id,
                "membership_id": target_membership.id,
            },
        )
    )

    assert response.status_code in [200, 204]
    assert not ProjectMembership.objects.filter(
        id=target_membership.id
    ).exists()


def test_project_manager_cannot_add_member_from_another_organization():
    owner_a = User.objects.create_user(email="owner30a@test.com", password="pass123")
    owner_b = User.objects.create_user(email="owner30b@test.com", password="pass123")
    manager = User.objects.create_user(email="manager30@test.com", password="pass123")
    outsider = User.objects.create_user(email="outsider30@test.com", password="pass123")

    org_a = Organization.objects.create(name="Org 30 A", created_by=owner_a)
    org_b = Organization.objects.create(name="Org 30 B", created_by=owner_b)

    OrganizationMembership.objects.create(
        organization=org_a, user=owner_a, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org_a, user=manager, role="MEMBER"
    )
    OrganizationMembership.objects.create(
        organization=org_b, user=owner_b, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org_b, user=outsider, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org_a,
        name="Cross Organization Membership Project",
        project_key="CROSS30",
        created_by=owner_a,
    )

    ProjectMembership.objects.create(
        project=project, user=manager, role="MANAGER", added_by=owner_a
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.post(
        reverse(
            "add-project-member",
            kwargs={"org_id": org_a.id, "project_id": project.id},
        ),
        {"user": outsider.id, "role": "MEMBER"},
        format="json",
    )

    assert response.status_code == 400
    assert not ProjectMembership.objects.filter(
        project=project, user=outsider
    ).exists()


def test_duplicate_project_key_is_rejected_within_same_organization():
    owner = User.objects.create_user(email="owner31@test.com", password="pass123")

    org = Organization.objects.create(name="Org 31", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    Project.objects.create(
        organization=org,
        name="Existing Project",
        project_key="DUP31",
        created_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.post(
        reverse("project-create", kwargs={"org_id": org.id}),
        {
            "name": "Duplicate Project",
            "project_key": "DUP31",
        },
        format="json",
    )

    assert response.status_code == 400
    assert Project.objects.filter(
        organization=org, project_key="DUP31"
    ).count() == 1


def test_same_project_key_is_allowed_in_different_organizations():
    owner_one = User.objects.create_user(email="owner32a@test.com", password="pass123")
    owner_two = User.objects.create_user(email="owner32b@test.com", password="pass123")

    org_one = Organization.objects.create(name="Org 32 A", created_by=owner_one)
    org_two = Organization.objects.create(name="Org 32 B", created_by=owner_two)

    OrganizationMembership.objects.create(
        organization=org_one, user=owner_one, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org_two, user=owner_two, role="OWNER"
    )

    Project.objects.create(
        organization=org_one,
        name="Project One",
        project_key="SHARED32",
        created_by=owner_one,
    )

    client = APIClient()
    client.force_authenticate(user=owner_two)

    response = client.post(
        reverse("project-create", kwargs={"org_id": org_two.id}),
        {
            "name": "Project Two",
            "project_key": "SHARED32",
        },
        format="json",
    )

    assert response.status_code == 201
    assert Project.objects.filter(
        organization=org_two, project_key="SHARED32"
    ).exists()


def test_project_cannot_be_assigned_team_from_another_organization():
    owner_one = User.objects.create_user(email="owner33a@test.com", password="pass123")
    owner_two = User.objects.create_user(email="owner33b@test.com", password="pass123")

    org_one = Organization.objects.create(name="Org 33 A", created_by=owner_one)
    org_two = Organization.objects.create(name="Org 33 B", created_by=owner_two)

    OrganizationMembership.objects.create(
        organization=org_one, user=owner_one, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org_two, user=owner_two, role="OWNER"
    )

    foreign_team = Team.objects.create(
        name="Foreign Team",
        organization=org_two,
        created_by=owner_two,
    )

    client = APIClient()
    client.force_authenticate(user=owner_one)

    response = client.post(
        reverse("project-create", kwargs={"org_id": org_one.id}),
        {
            "name": "Invalid Team Project",
            "project_key": "TEAM33",
            "team": foreign_team.id,
        },
        format="json",
    )

    assert response.status_code == 400
    assert not Project.objects.filter(
        organization=org_one, project_key="TEAM33"
    ).exists()


def test_project_start_date_cannot_be_after_target_end_date():
    owner = User.objects.create_user(email="owner34@test.com", password="pass123")

    org = Organization.objects.create(name="Org 34", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.post(
        reverse("project-create", kwargs={"org_id": org.id}),
        {
            "name": "Invalid Date Project",
            "project_key": "DATE34",
            "start_date": "2026-12-20",
            "target_end_date": "2026-12-10",
        },
        format="json",
    )

    assert response.status_code == 400
    assert not Project.objects.filter(
        organization=org, project_key="DATE34"
    ).exists()


def test_project_key_is_normalized_to_uppercase():
    owner = User.objects.create_user(email="owner35@test.com", password="pass123")

    org = Organization.objects.create(name="Org 35", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.post(
        reverse("project-create", kwargs={"org_id": org.id}),
        {
            "name": "Normalized Key Project",
            "project_key": "  work35  ",
        },
        format="json",
    )

    assert response.status_code == 201

    project = Project.objects.get(
        organization=org, name="Normalized Key Project"
    )
    assert project.project_key == "WORK35"


def test_project_update_rejects_duplicate_key_in_same_organization():
    owner = User.objects.create_user(email="owner36@test.com", password="pass123")

    org = Organization.objects.create(name="Org 36", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    project_one = Project.objects.create(
        organization=org,
        name="Project One",
        project_key="ONE36",
        created_by=owner,
    )

    Project.objects.create(
        organization=org,
        name="Project Two",
        project_key="TWO36",
        created_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.patch(
        reverse(
            "project-update",
            kwargs={"org_id": org.id, "project_id": project_one.id},
        ),
        {"project_key": "TWO36"},
        format="json",
    )

    assert response.status_code == 400

    project_one.refresh_from_db()
    assert project_one.project_key == "ONE36"


def test_project_update_rejects_team_from_another_organization():
    owner_one = User.objects.create_user(email="owner37a@test.com", password="pass123")
    owner_two = User.objects.create_user(email="owner37b@test.com", password="pass123")

    org_one = Organization.objects.create(name="Org 37 A", created_by=owner_one)
    org_two = Organization.objects.create(name="Org 37 B", created_by=owner_two)

    OrganizationMembership.objects.create(
        organization=org_one, user=owner_one, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org_two, user=owner_two, role="OWNER"
    )

    project = Project.objects.create(
        organization=org_one,
        name="Project 37",
        project_key="PROJ37",
        created_by=owner_one,
    )

    foreign_team = Team.objects.create(
        name="Foreign Team 37",
        organization=org_two,
        created_by=owner_two,
    )

    client = APIClient()
    client.force_authenticate(user=owner_one)

    response = client.patch(
        reverse(
            "project-update",
            kwargs={"org_id": org_one.id, "project_id": project.id},
        ),
        {"team": foreign_team.id},
        format="json",
    )

    assert response.status_code == 400

    project.refresh_from_db()
    assert project.team is None


def test_project_update_rejects_invalid_date_range():
    owner = User.objects.create_user(email="owner38@test.com", password="pass123")

    org = Organization.objects.create(name="Org 38", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    project = Project.objects.create(
        organization=org,
        name="Project 38",
        project_key="PROJ38",
        created_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.patch(
        reverse(
            "project-update",
            kwargs={"org_id": org.id, "project_id": project.id},
        ),
        {
            "start_date": "2026-12-20",
            "target_end_date": "2026-12-10",
        },
        format="json",
    )

    assert response.status_code == 400

    project.refresh_from_db()
    assert project.start_date is None
    assert project.target_end_date is None


def test_org_owner_can_update_project_details():
    owner = User.objects.create_user(email="owner39@test.com", password="pass123")

    org = Organization.objects.create(name="Org 39", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    project = Project.objects.create(
        organization=org,
        name="Original Project",
        project_key="PROJ39",
        created_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.patch(
        reverse(
            "project-update",
            kwargs={"org_id": org.id, "project_id": project.id},
        ),
        {
            "name": "Updated Project",
            "description": "Updated project description",
        },
        format="json",
    )

    assert response.status_code == 200

    project.refresh_from_db()
    assert project.name == "Updated Project"
    assert project.description == "Updated project description"


def test_project_status_cannot_be_changed_through_update_endpoint():
    owner = User.objects.create_user(email="owner40@test.com", password="pass123")

    org = Organization.objects.create(name="Org 40", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    project = Project.objects.create(
        organization=org,
        name="Project 40",
        project_key="PROJ40",
        status=Project.Status.PLANNING,
        created_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.patch(
        reverse(
            "project-update",
            kwargs={"org_id": org.id, "project_id": project.id},
        ),
        {"status": "COMPLETED"},
        format="json",
    )

    assert response.status_code == 200

    project.refresh_from_db()
    assert project.status == Project.Status.PLANNING

def test_org_admin_can_update_project_details():
    owner = User.objects.create_user(email="owner41@test.com", password="pass123")
    admin = User.objects.create_user(email="admin41@test.com", password="pass123")

    org = Organization.objects.create(name="Org 41", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=admin, role="ADMIN"
    )

    project = Project.objects.create(
        organization=org,
        name="Original Project",
        project_key="ADMIN41",
        created_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    response = client.patch(
        reverse(
            "project-update",
            kwargs={"org_id": org.id, "project_id": project.id},
        ),
        {"name": "Admin Updated Project"},
        format="json",
    )

    assert response.status_code == 200

    project.refresh_from_db()
    assert project.name == "Admin Updated Project"


def test_project_manager_cannot_update_project_they_are_only_a_member_of():
    owner = User.objects.create_user(email="owner42@test.com", password="pass123")
    manager = User.objects.create_user(email="manager42@test.com", password="pass123")

    org = Organization.objects.create(name="Org 42", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org,
        name="Another Project",
        project_key="MAN42",
        created_by=owner,
    )

    ProjectMembership.objects.create(
        project=project,
        user=manager,
        role="MEMBER",
        added_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.patch(
        reverse(
            "project-update",
            kwargs={"org_id": org.id, "project_id": project.id},
        ),
        {"name": "Unauthorized Update"},
        format="json",
    )

    assert response.status_code == 403

    project.refresh_from_db()
    assert project.name == "Another Project"


def test_non_organization_member_cannot_update_project():
    owner = User.objects.create_user(email="owner43@test.com", password="pass123")
    outsider = User.objects.create_user(email="outsider43@test.com", password="pass123")

    org = Organization.objects.create(name="Org 43", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    project = Project.objects.create(
        organization=org,
        name="Protected Project",
        project_key="PROT43",
        created_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=outsider)

    response = client.patch(
        reverse(
            "project-update",
            kwargs={"org_id": org.id, "project_id": project.id},
        ),
        {"name": "Unauthorized Update"},
        format="json",
    )

    assert response.status_code == 403

    project.refresh_from_db()
    assert project.name == "Protected Project"


def test_org_owner_can_view_project_without_explicit_project_membership():
    owner = User.objects.create_user(email="owner44@test.com", password="pass123")

    org = Organization.objects.create(name="Org 44", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    project = Project.objects.create(
        organization=org,
        name="Organization Project",
        project_key="OWNER44",
        created_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.get(
        reverse(
            "project-detail",
            kwargs={"org_id": org.id, "project_id": project.id},
        )
    )

    assert response.status_code == 200
    assert response.data["id"] == project.id

    assert not ProjectMembership.objects.filter(
        project=project, user=owner
    ).exists()


def test_archiving_already_archived_project_does_not_change_its_status():
    owner = User.objects.create_user(email="owner45@test.com", password="pass123")

    org = Organization.objects.create(name="Org 45", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )

    project = Project.objects.create(
        organization=org,
        name="Already Archived Project",
        project_key="ARCH45",
        status=Project.Status.ARCHIVED,
        created_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.post(
        reverse(
            "project-archive",
            kwargs={"org_id": org.id, "project_id": project.id},
        )
    )

    assert response.status_code == 200

    project.refresh_from_db()
    assert project.status == Project.Status.ARCHIVED

def test_unauthenticated_user_cannot_list_projects():
    owner = User.objects.create_user(email="owner46@test.com", password="pass123")
    org = Organization.objects.create(name="Org 46", created_by=owner)

    client = APIClient()

    response = client.get(
        reverse("project-list", kwargs={"org_id": org.id})
    )

    assert response.status_code == 403


def test_unauthenticated_user_cannot_view_project_details():
    owner = User.objects.create_user(email="owner47@test.com", password="pass123")
    org = Organization.objects.create(name="Org 47", created_by=owner)

    project = Project.objects.create(
        organization=org,
        name="Protected Project",
        project_key="PROT47",
        created_by=owner,
    )

    client = APIClient()

    response = client.get(
        reverse(
            "project-detail",
            kwargs={"org_id": org.id, "project_id": project.id},
        )
    )

    assert response.status_code == 403


def test_unauthenticated_user_cannot_update_project():
    owner = User.objects.create_user(email="owner48@test.com", password="pass123")
    org = Organization.objects.create(name="Org 48", created_by=owner)

    project = Project.objects.create(
        organization=org,
        name="Protected Project",
        project_key="PROT48",
        created_by=owner,
    )

    client = APIClient()

    response = client.patch(
        reverse(
            "project-update",
            kwargs={"org_id": org.id, "project_id": project.id},
        ),
        {"name": "Unauthorized Update"},
        format="json",
    )

    assert response.status_code == 403

    project.refresh_from_db()
    assert project.name == "Protected Project"


def test_unauthenticated_user_cannot_archive_project():
    owner = User.objects.create_user(email="owner49@test.com", password="pass123")
    org = Organization.objects.create(name="Org 49", created_by=owner)

    project = Project.objects.create(
        organization=org,
        name="Protected Project",
        project_key="PROT49",
        created_by=owner,
    )

    client = APIClient()

    response = client.post(
        reverse(
            "project-archive",
            kwargs={"org_id": org.id, "project_id": project.id},
        )
    )

    assert response.status_code == 403

    project.refresh_from_db()
    assert project.status != Project.Status.ARCHIVED


def test_unauthenticated_user_cannot_add_project_member():
    owner = User.objects.create_user(email="owner50@test.com", password="pass123")
    member = User.objects.create_user(email="member50@test.com", password="pass123")

    org = Organization.objects.create(name="Org 50", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org,
        name="Protected Membership Project",
        project_key="PROT50",
        created_by=owner,
    )

    client = APIClient()

    response = client.post(
        reverse(
            "add-project-member",
            kwargs={"org_id": org.id, "project_id": project.id},
        ),
        {"user": member.id, "role": "MEMBER"},
        format="json",
    )

    assert response.status_code == 403

    assert not ProjectMembership.objects.filter(
        project=project, user=member
    ).exists()


def test_org_admin_can_list_all_organization_projects():
    owner = User.objects.create_user(email="owner51@test.com", password="pass123")
    admin = User.objects.create_user(email="admin51@test.com", password="pass123")

    org = Organization.objects.create(name="Org 51", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=admin, role="ADMIN"
    )

    project_one = Project.objects.create(
        organization=org,
        name="Project One",
        project_key="ADMIN51A",
        created_by=owner,
    )
    project_two = Project.objects.create(
        organization=org,
        name="Project Two",
        project_key="ADMIN51B",
        created_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    response = client.get(
        reverse("project-list", kwargs={"org_id": org.id})
    )

    assert response.status_code == 200

    returned_ids = [item["id"] for item in response.data["results"]]
    assert project_one.id in returned_ids
    assert project_two.id in returned_ids


def test_project_manager_only_sees_projects_they_belong_to():
    owner = User.objects.create_user(email="owner52@test.com", password="pass123")
    manager = User.objects.create_user(email="manager52@test.com", password="pass123")

    org = Organization.objects.create(name="Org 52", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager, role="MEMBER"
    )

    managed_project = Project.objects.create(
        organization=org,
        name="Managed Project",
        project_key="MANAGED52",
        created_by=owner,
    )
    other_project = Project.objects.create(
        organization=org,
        name="Other Project",
        project_key="OTHER52",
        created_by=owner,
    )

    ProjectMembership.objects.create(
        project=managed_project,
        user=manager,
        role="MANAGER",
        added_by=owner,
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.get(
        reverse("project-list", kwargs={"org_id": org.id})
    )

    assert response.status_code == 200

    returned_ids = [item["id"] for item in response.data["results"]]
    assert managed_project.id in returned_ids
    assert other_project.id not in returned_ids


def test_project_manager_cannot_update_project_from_another_organization():
    owner_a = User.objects.create_user(email="owner53a@test.com", password="pass123")
    owner_b = User.objects.create_user(email="owner53b@test.com", password="pass123")
    manager = User.objects.create_user(email="manager53@test.com", password="pass123")

    org_a = Organization.objects.create(name="Org 53 A", created_by=owner_a)
    org_b = Organization.objects.create(name="Org 53 B", created_by=owner_b)

    OrganizationMembership.objects.create(
        organization=org_a, user=owner_a, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org_a, user=manager, role="MEMBER"
    )
    OrganizationMembership.objects.create(
        organization=org_b, user=owner_b, role="OWNER"
    )

    foreign_project = Project.objects.create(
        organization=org_b,
        name="Foreign Project",
        project_key="FOREIGN53",
        created_by=owner_b,
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.patch(
        reverse(
            "project-update",
            kwargs={
                "org_id": org_a.id,
                "project_id": foreign_project.id,
            },
        ),
        {"name": "Unauthorized Update"},
        format="json",
    )

    assert response.status_code == 403

    foreign_project.refresh_from_db()
    assert foreign_project.name == "Foreign Project"


def test_project_manager_cannot_archive_project_from_another_organization():
    owner_a = User.objects.create_user(email="owner54a@test.com", password="pass123")
    owner_b = User.objects.create_user(email="owner54b@test.com", password="pass123")
    manager = User.objects.create_user(email="manager54@test.com", password="pass123")

    org_a = Organization.objects.create(name="Org 54 A", created_by=owner_a)
    org_b = Organization.objects.create(name="Org 54 B", created_by=owner_b)

    OrganizationMembership.objects.create(
        organization=org_a, user=owner_a, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org_a, user=manager, role="MEMBER"
    )
    OrganizationMembership.objects.create(
        organization=org_b, user=owner_b, role="OWNER"
    )

    foreign_project = Project.objects.create(
        organization=org_b,
        name="Foreign Project",
        project_key="FOREIGN54",
        created_by=owner_b,
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.post(
        reverse(
            "project-archive",
            kwargs={
                "org_id": org_a.id,
                "project_id": foreign_project.id,
            },
        )
    )

    assert response.status_code == 404

    foreign_project.refresh_from_db()
    assert foreign_project.status != Project.Status.ARCHIVED


def test_project_manager_cannot_add_member_to_project_from_another_organization():
    owner_a = User.objects.create_user(email="owner55a@test.com", password="pass123")
    owner_b = User.objects.create_user(email="owner55b@test.com", password="pass123")
    manager = User.objects.create_user(email="manager55@test.com", password="pass123")
    member = User.objects.create_user(email="member55@test.com", password="pass123")

    org_a = Organization.objects.create(name="Org 55 A", created_by=owner_a)
    org_b = Organization.objects.create(name="Org 55 B", created_by=owner_b)

    OrganizationMembership.objects.create(
        organization=org_a, user=owner_a, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org_a, user=manager, role="MEMBER"
    )
    OrganizationMembership.objects.create(
        organization=org_b, user=owner_b, role="OWNER"
    )
    OrganizationMembership.objects.create(
        organization=org_b, user=member, role="MEMBER"
    )

    foreign_project = Project.objects.create(
        organization=org_b,
        name="Foreign Project",
        project_key="FOREIGN55",
        created_by=owner_b,
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.post(
        reverse(
            "add-project-member",
            kwargs={
                "org_id": org_a.id,
                "project_id": foreign_project.id,
            },
        ),
        {"user": member.id, "role": "MEMBER"},
        format="json",
    )

    assert response.status_code == 404

    assert not ProjectMembership.objects.filter(
        project=foreign_project,
        user=member,
    ).exists()










































