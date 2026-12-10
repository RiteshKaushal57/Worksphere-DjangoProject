from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.organizations.models import Organization, OrganizationMembership
from apps.projects.models import Project, ProjectMembership
from apps.tasks.models import Task

import pytest

User = get_user_model()

pytestmark = pytest.mark.django_db


# 1. Project member can create a task
def test_project_member_can_create_task():
    owner = User.objects.create_user(
        email="owner1@test.com",
        password="password123"
    )
    member = User.objects.create_user(
        email="member1@test.com",
        password="password123"
    )

    org = Organization.objects.create(
    name="Org 1",
    created_by=owner
)

    OrganizationMembership.objects.create(
        organization=org,
        user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org,
        user=member,
        role=OrganizationMembership.Role.MEMBER
    )

    project = Project.objects.create(
        organization=org,
        name="Project 1",
        project_key="PROJ1",
        created_by=owner
    )

    ProjectMembership.objects.create(
        project=project,
        user=member,
        role=ProjectMembership.Role.MEMBER,
        added_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("task-create", kwargs={
            "org_id": org.id,
            "project_id": project.id
        }),
        {"title": "Test task"},
        format="json"
    )

    assert response.status_code == 201
    assert Task.objects.filter(
        project=project,
        title="Test task",
        reporter=member
    ).exists()


# 2. Organization member without project access cannot create a task
def test_non_project_member_cannot_create_task():
    owner = User.objects.create_user(
        email="owner2@test.com",
        password="password123"
    )
    member = User.objects.create_user(
        email="member2@test.com",
        password="password123"
    )

    org = Organization.objects.create(
    name="Org 1",
    created_by=owner
)

    OrganizationMembership.objects.create(
        organization=org,
        user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org,
        user=member,
        role=OrganizationMembership.Role.MEMBER
    )

    project = Project.objects.create(
        organization=org,
        name="Project 2",
        project_key="PROJ2",
        created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("task-create", kwargs={
            "org_id": org.id,
            "project_id": project.id
        }),
        {"title": "Unauthorized task"},
        format="json"
    )

    assert response.status_code == 403
    assert not Task.objects.filter(title="Unauthorized task").exists()


# 3. Organization admin can create a task without project membership
def test_org_admin_can_create_task_without_project_membership():
    owner = User.objects.create_user(
        email="owner3@test.com",
        password="password123"
    )
    admin = User.objects.create_user(
        email="admin3@test.com",
        password="password123"
    )

    org = Organization.objects.create(
    name="Org 1",
    created_by=owner
)

    OrganizationMembership.objects.create(
        organization=org,
        user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org,
        user=admin,
        role=OrganizationMembership.Role.ADMIN
    )

    project = Project.objects.create(
        organization=org,
        name="Project 3",
        project_key="PROJ3",
        created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    response = client.post(
        reverse("task-create", kwargs={
            "org_id": org.id,
            "project_id": project.id
        }),
        {"title": "Admin-created task"},
        format="json"
    )

    assert response.status_code == 201
    assert Task.objects.filter(
        project=project,
        title="Admin-created task",
        reporter=admin
    ).exists()


# 4. Tasks cannot be created in archived projects
def test_cannot_create_task_in_archived_project():
    owner = User.objects.create_user(
        email="owner4@test.com",
        password="password123"
    )

    org = Organization.objects.create(
    name="Org 1",
    created_by=owner
)

    OrganizationMembership.objects.create(
        organization=org,
        user=owner,
        role=OrganizationMembership.Role.OWNER
    )

    project = Project.objects.create(
        organization=org,
        name="Archived Project",
        project_key="PROJ4",
        created_by=owner,
        status=Project.Status.ARCHIVED
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.post(
        reverse("task-create", kwargs={
            "org_id": org.id,
            "project_id": project.id
        }),
        {"title": "Task in archived project"},
        format="json"
    )

    assert response.status_code == 403
    assert not Task.objects.filter(
        title="Task in archived project"
    ).exists()


# 5. Cannot assign a task to someone who is not a project member
def test_cannot_assign_task_to_non_project_member():
    owner = User.objects.create_user(
        email="owner5@test.com",
        password="password123"
    )
    member = User.objects.create_user(
        email="member5@test.com",
        password="password123"
    )
    other_member = User.objects.create_user(
        email="other5@test.com",
        password="password123"
    )

    org = Organization.objects.create(
    name="Org 1",
    created_by=owner
)

    for user, role in [
        (owner, OrganizationMembership.Role.OWNER),
        (member, OrganizationMembership.Role.MEMBER),
        (other_member, OrganizationMembership.Role.MEMBER)
    ]:
        OrganizationMembership.objects.create(
            organization=org,
            user=user,
            role=role
        )

    project = Project.objects.create(
        organization=org,
        name="Project 5",
        project_key="PROJ5",
        created_by=owner
    )

    ProjectMembership.objects.create(
        project=project,
        user=member,
        role=ProjectMembership.Role.MEMBER,
        added_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("task-create", kwargs={
            "org_id": org.id,
            "project_id": project.id
        }),
        {
            "title": "Assigned task",
            "assignee_id": other_member.id
        },
        format="json"
    )

    assert response.status_code == 400
    assert not Task.objects.filter(title="Assigned task").exists()

# 6. Project member can list tasks in their project
def test_project_member_can_list_tasks():
    owner = User.objects.create_user(email="owner6@test.com", password="password123")
    member = User.objects.create_user(email="member6@test.com", password="password123")

    org = Organization.objects.create(name="Org 6", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=member,
        role=OrganizationMembership.Role.MEMBER
    )

    project = Project.objects.create(
        organization=org, name="Project 6",
        project_key="PROJ6", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project, user=member,
        role=ProjectMembership.Role.MEMBER, added_by=owner
    )

    Task.objects.create(
        project=project, title="Task 1", reporter=owner
    )
    Task.objects.create(
        project=project, title="Task 2", reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(reverse("task-list", kwargs={
        "org_id": org.id,
        "project_id": project.id
    }))

    assert response.status_code == 200
    assert response.data["count"] == 2


# 7. Organization member without project access cannot list tasks
def test_non_project_member_cannot_list_tasks():
    owner = User.objects.create_user(email="owner7@test.com", password="password123")
    member = User.objects.create_user(email="member7@test.com", password="password123")

    org = Organization.objects.create(name="Org 7", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=member,
        role=OrganizationMembership.Role.MEMBER
    )

    project = Project.objects.create(
        organization=org, name="Project 7",
        project_key="PROJ7", created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(reverse("task-list", kwargs={
        "org_id": org.id,
        "project_id": project.id
    }))

    assert response.status_code == 403


# 8. Organization admin can list tasks without project membership
def test_org_admin_can_list_tasks_without_project_membership():
    owner = User.objects.create_user(email="owner8@test.com", password="password123")
    admin = User.objects.create_user(email="admin8@test.com", password="password123")

    org = Organization.objects.create(name="Org 8", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=admin,
        role=OrganizationMembership.Role.ADMIN
    )

    project = Project.objects.create(
        organization=org, name="Project 8",
        project_key="PROJ8", created_by=owner
    )

    Task.objects.create(
        project=project, title="Admin visible task", reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    response = client.get(reverse("task-list", kwargs={
        "org_id": org.id,
        "project_id": project.id
    }))

    assert response.status_code == 200
    assert response.data["count"] == 1


# 9. Project member can view task details
def test_project_member_can_view_task_detail():
    owner = User.objects.create_user(email="owner9@test.com", password="password123")
    member = User.objects.create_user(email="member9@test.com", password="password123")

    org = Organization.objects.create(name="Org 9", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=member,
        role=OrganizationMembership.Role.MEMBER
    )

    project = Project.objects.create(
        organization=org, name="Project 9",
        project_key="PROJ9", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project, user=member,
        role=ProjectMembership.Role.MEMBER, added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Visible task", reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(reverse("task-detail", kwargs={
        "org_id": org.id,
        "project_id": project.id,
        "task_id": task.id
    }))

    assert response.status_code == 200
    assert response.data["title"] == "Visible task"


# 10. Organization member without project access cannot view task details
def test_non_project_member_cannot_view_task_detail():
    owner = User.objects.create_user(email="owner10@test.com", password="password123")
    member = User.objects.create_user(email="member10@test.com", password="password123")

    org = Organization.objects.create(name="Org 10", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=member,
        role=OrganizationMembership.Role.MEMBER
    )

    project = Project.objects.create(
        organization=org, name="Project 10",
        project_key="PROJ10", created_by=owner
    )

    task = Task.objects.create(
        project=project, title="Private task", reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(reverse("task-detail", kwargs={
        "org_id": org.id,
        "project_id": project.id,
        "task_id": task.id
    }))

    assert response.status_code == 403

# 11. Project Manager can update any task in their project
def test_project_manager_can_update_any_task():
    owner = User.objects.create_user(email="owner11@test.com", password="password123")
    manager = User.objects.create_user(email="manager11@test.com", password="password123")
    member = User.objects.create_user(email="member11@test.com", password="password123")

    org = Organization.objects.create(name="Org 11", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager,
        role=OrganizationMembership.Role.MEMBER
    )
    OrganizationMembership.objects.create(
        organization=org, user=member,
        role=OrganizationMembership.Role.MEMBER
    )

    project = Project.objects.create(
        organization=org, name="Project 11",
        project_key="PROJ11", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project, user=manager,
        role=ProjectMembership.Role.MANAGER, added_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member,
        role=ProjectMembership.Role.MEMBER, added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Original title", reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.patch(
        reverse("task-update", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"title": "Updated by manager"},
        format="json"
    )

    task.refresh_from_db()

    assert response.status_code == 200
    assert task.title == "Updated by manager"


# 12. Project member can update their own assigned task
def test_assignee_can_update_own_task():
    owner = User.objects.create_user(email="owner12@test.com", password="password123")
    member = User.objects.create_user(email="member12@test.com", password="password123")

    org = Organization.objects.create(name="Org 12", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=member,
        role=OrganizationMembership.Role.MEMBER
    )

    project = Project.objects.create(
        organization=org, name="Project 12",
        project_key="PROJ12", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project, user=member,
        role=ProjectMembership.Role.MEMBER, added_by=owner
    )

    task = Task.objects.create(
        project=project,
        title="Assigned task",
        reporter=owner,
        assignee=member
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.patch(
        reverse("task-update", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"description": "Updated description"},
        format="json"
    )

    task.refresh_from_db()

    assert response.status_code == 200
    assert task.description == "Updated description"


# 13. Project member cannot update a task assigned to someone else
def test_member_cannot_update_another_users_task():
    owner = User.objects.create_user(email="owner13@test.com", password="password123")
    member = User.objects.create_user(email="member13@test.com", password="password123")
    assignee = User.objects.create_user(email="assignee13@test.com", password="password123")

    org = Organization.objects.create(name="Org 13", created_by=owner)

    for user, role in [
        (owner, OrganizationMembership.Role.OWNER),
        (member, OrganizationMembership.Role.MEMBER),
        (assignee, OrganizationMembership.Role.MEMBER)
    ]:
        OrganizationMembership.objects.create(
            organization=org, user=user, role=role
        )

    project = Project.objects.create(
        organization=org, name="Project 13",
        project_key="PROJ13", created_by=owner
    )

    for user in [member, assignee]:
        ProjectMembership.objects.create(
            project=project, user=user,
            role=ProjectMembership.Role.MEMBER, added_by=owner
        )

    task = Task.objects.create(
        project=project,
        title="Another user's task",
        reporter=owner,
        assignee=assignee
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.patch(
        reverse("task-update", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"description": "Unauthorized change"},
        format="json"
    )

    assert response.status_code == 404

    task.refresh_from_db()
    assert task.description == ""


# 14. Regular project member cannot reassign a task
def test_regular_member_cannot_reassign_task():
    owner = User.objects.create_user(email="owner14@test.com", password="password123")
    member = User.objects.create_user(email="member14@test.com", password="password123")
    other = User.objects.create_user(email="other14@test.com", password="password123")

    org = Organization.objects.create(name="Org 14", created_by=owner)

    for user, role in [
        (owner, OrganizationMembership.Role.OWNER),
        (member, OrganizationMembership.Role.MEMBER),
        (other, OrganizationMembership.Role.MEMBER)
    ]:
        OrganizationMembership.objects.create(
            organization=org, user=user, role=role
        )

    project = Project.objects.create(
        organization=org, name="Project 14",
        project_key="PROJ14", created_by=owner
    )

    for user in [member, other]:
        ProjectMembership.objects.create(
            project=project, user=user,
            role=ProjectMembership.Role.MEMBER, added_by=owner
        )

    task = Task.objects.create(
        project=project,
        title="My task",
        reporter=owner,
        assignee=member
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.patch(
        reverse("task-update", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"assignee_id": other.id},
        format="json"
    )

    assert response.status_code == 400

    task.refresh_from_db()
    assert task.assignee == member


# 15. Project Manager can reassign a task to another project member
def test_project_manager_can_reassign_task():
    owner = User.objects.create_user(email="owner15@test.com", password="password123")
    manager = User.objects.create_user(email="manager15@test.com", password="password123")
    member = User.objects.create_user(email="member15@test.com", password="password123")

    org = Organization.objects.create(name="Org 15", created_by=owner)

    for user, role in [
        (owner, OrganizationMembership.Role.OWNER),
        (manager, OrganizationMembership.Role.MEMBER),
        (member, OrganizationMembership.Role.MEMBER)
    ]:
        OrganizationMembership.objects.create(
            organization=org, user=user, role=role
        )

    project = Project.objects.create(
        organization=org, name="Project 15",
        project_key="PROJ15", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project, user=manager,
        role=ProjectMembership.Role.MANAGER, added_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member,
        role=ProjectMembership.Role.MEMBER, added_by=owner
    )

    task = Task.objects.create(
        project=project,
        title="Task to reassign",
        reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.patch(
        reverse("task-update", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"assignee_id": member.id},
        format="json"
    )

    task.refresh_from_db()

    assert response.status_code == 200
    assert task.assignee == member


# 16. Project Manager can delete a task
def test_project_manager_can_delete_task():
    owner = User.objects.create_user(email="owner16@test.com", password="password123")
    manager = User.objects.create_user(email="manager16@test.com", password="password123")

    org = Organization.objects.create(name="Org 16", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager,
        role=OrganizationMembership.Role.MEMBER
    )

    project = Project.objects.create(
        organization=org, name="Project 16",
        project_key="PROJ16", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project, user=manager,
        role=ProjectMembership.Role.MANAGER, added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Delete me", reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.delete(reverse("task-delete", kwargs={
        "org_id": org.id,
        "project_id": project.id,
        "task_id": task.id
    }))

    assert response.status_code == 204
    assert not Task.objects.filter(id=task.id).exists()


# 17. Regular project member cannot delete a task
def test_regular_member_cannot_delete_task():
    owner = User.objects.create_user(email="owner17@test.com", password="password123")
    member = User.objects.create_user(email="member17@test.com", password="password123")

    org = Organization.objects.create(name="Org 17", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=member,
        role=OrganizationMembership.Role.MEMBER
    )

    project = Project.objects.create(
        organization=org, name="Project 17",
        project_key="PROJ17", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project, user=member,
        role=ProjectMembership.Role.MEMBER, added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Protected task", reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.delete(reverse("task-delete", kwargs={
        "org_id": org.id,
        "project_id": project.id,
        "task_id": task.id
    }))

    assert response.status_code == 403
    assert Task.objects.filter(id=task.id).exists()


# 18. Organization admin can delete a task
def test_org_admin_can_delete_task():
    owner = User.objects.create_user(email="owner18@test.com", password="password123")
    admin = User.objects.create_user(email="admin18@test.com", password="password123")

    org = Organization.objects.create(name="Org 18", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=admin,
        role=OrganizationMembership.Role.ADMIN
    )

    project = Project.objects.create(
        organization=org, name="Project 18",
        project_key="PROJ18", created_by=owner
    )

    task = Task.objects.create(
        project=project, title="Admin delete task", reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=admin)

    response = client.delete(reverse("task-delete", kwargs={
        "org_id": org.id,
        "project_id": project.id,
        "task_id": task.id
    }))

    assert response.status_code == 204
    assert not Task.objects.filter(id=task.id).exists()


# 19. Project Manager cannot delete tasks in an archived project
def test_project_manager_cannot_delete_task_in_archived_project():
    owner = User.objects.create_user(email="owner19@test.com", password="password123")
    manager = User.objects.create_user(email="manager19@test.com", password="password123")

    org = Organization.objects.create(name="Org 19", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager,
        role=OrganizationMembership.Role.MEMBER
    )

    project = Project.objects.create(
        organization=org,
        name="Archived Project",
        project_key="PROJ19",
        created_by=owner,
        status=Project.Status.ARCHIVED
    )

    ProjectMembership.objects.create(
        project=project, user=manager,
        role=ProjectMembership.Role.MANAGER, added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Archived task", reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.delete(reverse("task-delete", kwargs={
        "org_id": org.id,
        "project_id": project.id,
        "task_id": task.id
    }))

    assert response.status_code == 403
    assert Task.objects.filter(id=task.id).exists()


# 20. Project Manager cannot update tasks in an archived project
def test_project_manager_cannot_update_task_in_archived_project():
    owner = User.objects.create_user(email="owner20@test.com", password="password123")
    manager = User.objects.create_user(email="manager20@test.com", password="password123")

    org = Organization.objects.create(name="Org 20", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager,
        role=OrganizationMembership.Role.MEMBER
    )

    project = Project.objects.create(
        organization=org,
        name="Archived Project",
        project_key="PROJ20",
        created_by=owner,
        status=Project.Status.ARCHIVED
    )

    ProjectMembership.objects.create(
        project=project, user=manager,
        role=ProjectMembership.Role.MANAGER, added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Archived task", reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.patch(
        reverse("task-update", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"title": "Updated title"},
        format="json"
    )

    assert response.status_code == 403

    task.refresh_from_db()
    assert task.title == "Archived task"


# 21. Assigned project member can move a task from TODO to IN_PROGRESS
def test_assigned_member_can_start_task():
    owner = User.objects.create_user(email="owner21@test.com", password="password123")
    member = User.objects.create_user(email="member21@test.com", password="password123")

    org = Organization.objects.create(name="Org 21", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=member,
        role=OrganizationMembership.Role.MEMBER
    )

    project = Project.objects.create(
        organization=org, name="Project 21",
        project_key="PROJ21", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project, user=member,
        role=ProjectMembership.Role.MEMBER, added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Start task",
        reporter=owner, assignee=member,
        status=Task.Status.TODO
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("task-transition", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"to_status": Task.Status.IN_PROGRESS},
        format="json"
    )

    assert response.status_code == 200

    task.refresh_from_db()
    assert task.status == Task.Status.IN_PROGRESS


# 22. Assigned project member cannot reopen a DONE task
def test_assigned_member_cannot_reopen_done_task():
    owner = User.objects.create_user(email="owner22@test.com", password="password123")
    member = User.objects.create_user(email="member22@test.com", password="password123")

    org = Organization.objects.create(name="Org 22", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=member,
        role=OrganizationMembership.Role.MEMBER
    )

    project = Project.objects.create(
        organization=org, name="Project 22",
        project_key="PROJ22", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project, user=member,
        role=ProjectMembership.Role.MEMBER, added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Completed task",
        reporter=owner, assignee=member,
        status=Task.Status.DONE
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("task-transition", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"to_status": Task.Status.IN_PROGRESS},
        format="json"
    )

    assert response.status_code == 403

    task.refresh_from_db()
    assert task.status == Task.Status.DONE


# 23. Project Manager can reopen a DONE task
def test_project_manager_can_reopen_done_task():
    owner = User.objects.create_user(email="owner23@test.com", password="password123")
    manager = User.objects.create_user(email="manager23@test.com", password="password123")

    org = Organization.objects.create(name="Org 23", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager,
        role=OrganizationMembership.Role.MEMBER
    )

    project = Project.objects.create(
        organization=org, name="Project 23",
        project_key="PROJ23", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project, user=manager,
        role=ProjectMembership.Role.MANAGER, added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Completed task",
        reporter=owner, status=Task.Status.DONE
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.post(
        reverse("task-transition", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"to_status": Task.Status.IN_PROGRESS},
        format="json"
    )

    assert response.status_code == 200

    task.refresh_from_db()
    assert task.status == Task.Status.IN_PROGRESS
    assert task.completed_at is None


# 24. Invalid task status transition is rejected
def test_invalid_task_status_transition_is_rejected():
    owner = User.objects.create_user(email="owner24@test.com", password="password123")

    org = Organization.objects.create(name="Org 24", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )

    project = Project.objects.create(
        organization=org, name="Project 24",
        project_key="PROJ24", created_by=owner
    )

    task = Task.objects.create(
        project=project, title="Todo task",
        reporter=owner, status=Task.Status.TODO
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.post(
        reverse("task-transition", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"to_status": Task.Status.DONE},
        format="json"
    )

    assert response.status_code == 400

    task.refresh_from_db()
    assert task.status == Task.Status.TODO
    assert task.completed_at is None


# 25. Transitioning a task to DONE sets completed_at
def test_transitioning_task_to_done_sets_completed_at():
    owner = User.objects.create_user(email="owner25@test.com", password="password123")

    org = Organization.objects.create(name="Org 25", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )

    project = Project.objects.create(
        organization=org, name="Project 25",
        project_key="PROJ25", created_by=owner
    )

    task = Task.objects.create(
        project=project, title="In progress task",
        reporter=owner, status=Task.Status.IN_PROGRESS
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.post(
        reverse("task-transition", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"to_status": Task.Status.DONE},
        format="json"
    )

    assert response.status_code == 200

    task.refresh_from_db()
    assert task.status == Task.Status.DONE
    assert task.completed_at is not None


# 26. Project member cannot access a task belonging to another project
def test_cannot_transition_task_from_another_project():
    owner = User.objects.create_user(email="owner26@test.com", password="password123")
    manager = User.objects.create_user(email="manager26@test.com", password="password123")

    org = Organization.objects.create(name="Org 26", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager,
        role=OrganizationMembership.Role.MEMBER
    )

    project_a = Project.objects.create(
        organization=org, name="Project A",
        project_key="PROJ26A", created_by=owner
    )
    project_b = Project.objects.create(
        organization=org, name="Project B",
        project_key="PROJ26B", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project_a, user=manager,
        role=ProjectMembership.Role.MANAGER, added_by=owner
    )

    task_b = Task.objects.create(
        project=project_b, title="Another project's task",
        reporter=owner, status=Task.Status.TODO
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.post(
        reverse("task-transition", kwargs={
            "org_id": org.id,
            "project_id": project_a.id,
            "task_id": task_b.id
        }),
        {"to_status": Task.Status.IN_PROGRESS},
        format="json"
    )

    assert response.status_code == 404

    task_b.refresh_from_db()
    assert task_b.status == Task.Status.TODO


# 27. Organization member cannot access a project from another organization
def test_cannot_transition_task_using_another_organizations_project():
    owner_a = User.objects.create_user(email="owner27a@test.com", password="password123")
    owner_b = User.objects.create_user(email="owner27b@test.com", password="password123")
    member_a = User.objects.create_user(email="member27@test.com", password="password123")

    org_a = Organization.objects.create(name="Org 27 A", created_by=owner_a)
    org_b = Organization.objects.create(name="Org 27 B", created_by=owner_b)

    OrganizationMembership.objects.create(
        organization=org_a, user=owner_a,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org_a, user=member_a,
        role=OrganizationMembership.Role.MEMBER
    )
    OrganizationMembership.objects.create(
        organization=org_b, user=owner_b,
        role=OrganizationMembership.Role.OWNER
    )

    project_b = Project.objects.create(
        organization=org_b, name="Project B",
        project_key="PROJ27B", created_by=owner_b
    )

    task_b = Task.objects.create(
        project=project_b, title="Foreign organization task",
        reporter=owner_b, status=Task.Status.TODO
    )

    client = APIClient()
    client.force_authenticate(user=member_a)

    response = client.post(
        reverse("task-transition", kwargs={
            "org_id": org_a.id,
            "project_id": project_b.id,
            "task_id": task_b.id
        }),
        {"to_status": Task.Status.IN_PROGRESS},
        format="json"
    )

    assert response.status_code == 404

    task_b.refresh_from_db()
    assert task_b.status == Task.Status.TODO


# 28. User who is not a project member cannot transition a task
def test_non_project_member_cannot_transition_task():
    owner = User.objects.create_user(email="owner28@test.com", password="password123")
    org_member = User.objects.create_user(email="member28@test.com", password="password123")

    org = Organization.objects.create(name="Org 28", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=org_member,
        role=OrganizationMembership.Role.MEMBER
    )

    project = Project.objects.create(
        organization=org, name="Project 28",
        project_key="PROJ28", created_by=owner
    )

    task = Task.objects.create(
        project=project, title="Protected task",
        reporter=owner, status=Task.Status.TODO
    )

    client = APIClient()
    client.force_authenticate(user=org_member)

    response = client.post(
        reverse("task-transition", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"to_status": Task.Status.IN_PROGRESS},
        format="json"
    )

    assert response.status_code == 403

    task.refresh_from_db()
    assert task.status == Task.Status.TODO


# 29. Project member who is not the assignee cannot transition a task
def test_unassigned_project_member_cannot_transition_task():
    owner = User.objects.create_user(email="owner29@test.com", password="password123")
    assignee = User.objects.create_user(email="assignee29@test.com", password="password123")
    member = User.objects.create_user(email="member29@test.com", password="password123")

    org = Organization.objects.create(name="Org 29", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=assignee,
        role=OrganizationMembership.Role.MEMBER
    )
    OrganizationMembership.objects.create(
        organization=org, user=member,
        role=OrganizationMembership.Role.MEMBER
    )

    project = Project.objects.create(
        organization=org, name="Project 29",
        project_key="PROJ29", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project, user=assignee,
        role=ProjectMembership.Role.MEMBER, added_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member,
        role=ProjectMembership.Role.MEMBER, added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Assigned task",
        reporter=owner, assignee=assignee,
        status=Task.Status.TODO
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("task-transition", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"to_status": Task.Status.IN_PROGRESS},
        format="json"
    )

    assert response.status_code == 403

    task.refresh_from_db()
    assert task.status == Task.Status.TODO


# 30. Task status cannot be changed in an archived project
def test_cannot_transition_task_in_archived_project():
    owner = User.objects.create_user(email="owner30@test.com", password="password123")

    org = Organization.objects.create(name="Org 30", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )

    project = Project.objects.create(
        organization=org,
        name="Archived Project",
        project_key="PROJ30",
        created_by=owner,
        status=Project.Status.ARCHIVED
    )

    task = Task.objects.create(
        project=project, title="Archived task",
        reporter=owner, status=Task.Status.TODO
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.post(
        reverse("task-transition", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"to_status": Task.Status.IN_PROGRESS},
        format="json"
    )

    assert response.status_code == 403

    task.refresh_from_db()
    assert task.status == Task.Status.TODO

# 31. Cannot view a task belonging to another project
def test_cannot_view_task_from_another_project():
    owner = User.objects.create_user(email="owner31@test.com", password="password123")
    manager = User.objects.create_user(email="manager31@test.com", password="password123")

    org = Organization.objects.create(name="Org 31", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager,
        role=OrganizationMembership.Role.MEMBER
    )

    project_a = Project.objects.create(
        organization=org, name="Project A",
        project_key="PROJ31A", created_by=owner
    )
    project_b = Project.objects.create(
        organization=org, name="Project B",
        project_key="PROJ31B", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project_a, user=manager,
        role=ProjectMembership.Role.MANAGER, added_by=owner
    )

    task_b = Task.objects.create(
        project=project_b, title="Private task",
        reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.get(reverse("task-detail", kwargs={
        "org_id": org.id,
        "project_id": project_a.id,
        "task_id": task_b.id
    }))

    assert response.status_code == 404


# 32. Cannot update a task belonging to another project
def test_cannot_update_task_from_another_project():
    owner = User.objects.create_user(email="owner32@test.com", password="password123")
    manager = User.objects.create_user(email="manager32@test.com", password="password123")

    org = Organization.objects.create(name="Org 32", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager,
        role=OrganizationMembership.Role.MEMBER
    )

    project_a = Project.objects.create(
        organization=org, name="Project A",
        project_key="PROJ32A", created_by=owner
    )
    project_b = Project.objects.create(
        organization=org, name="Project B",
        project_key="PROJ32B", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project_a, user=manager,
        role=ProjectMembership.Role.MANAGER, added_by=owner
    )

    task_b = Task.objects.create(
        project=project_b, title="Original title",
        reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.patch(
        reverse("task-update", kwargs={
            "org_id": org.id,
            "project_id": project_a.id,
            "task_id": task_b.id
        }),
        {"title": "Unauthorized change"},
        format="json"
    )

    assert response.status_code == 404

    task_b.refresh_from_db()
    assert task_b.title == "Original title"


# 33. Cannot delete a task belonging to another project
def test_cannot_delete_task_from_another_project():
    owner = User.objects.create_user(email="owner33@test.com", password="password123")
    manager = User.objects.create_user(email="manager33@test.com", password="password123")

    org = Organization.objects.create(name="Org 33", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager,
        role=OrganizationMembership.Role.MEMBER
    )

    project_a = Project.objects.create(
        organization=org, name="Project A",
        project_key="PROJ33A", created_by=owner
    )
    project_b = Project.objects.create(
        organization=org, name="Project B",
        project_key="PROJ33B", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project_a, user=manager,
        role=ProjectMembership.Role.MANAGER, added_by=owner
    )

    task_b = Task.objects.create(
        project=project_b, title="Protected task",
        reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.delete(reverse("task-delete", kwargs={
        "org_id": org.id,
        "project_id": project_a.id,
        "task_id": task_b.id
    }))

    assert response.status_code == 404
    assert Task.objects.filter(id=task_b.id).exists()


# 34. Cannot view a task using another organization's project ID
def test_cannot_view_task_using_another_organizations_project():
    owner_a = User.objects.create_user(email="owner34a@test.com", password="password123")
    owner_b = User.objects.create_user(email="owner34b@test.com", password="password123")
    member_a = User.objects.create_user(email="member34@test.com", password="password123")

    org_a = Organization.objects.create(name="Org 34 A", created_by=owner_a)
    org_b = Organization.objects.create(name="Org 34 B", created_by=owner_b)

    OrganizationMembership.objects.create(
        organization=org_a, user=owner_a,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org_a, user=member_a,
        role=OrganizationMembership.Role.MEMBER
    )
    OrganizationMembership.objects.create(
        organization=org_b, user=owner_b,
        role=OrganizationMembership.Role.OWNER
    )

    project_b = Project.objects.create(
        organization=org_b, name="Foreign project",
        project_key="PROJ34B", created_by=owner_b
    )

    task_b = Task.objects.create(
        project=project_b, title="Foreign task",
        reporter=owner_b
    )

    client = APIClient()
    client.force_authenticate(user=member_a)

    response = client.get(reverse("task-detail", kwargs={
        "org_id": org_a.id,
        "project_id": project_b.id,
        "task_id": task_b.id
    }))

    assert response.status_code == 404


# 35. Cannot create a task using another organization's project ID
def test_cannot_create_task_using_another_organizations_project():
    owner_a = User.objects.create_user(email="owner35a@test.com", password="password123")
    owner_b = User.objects.create_user(email="owner35b@test.com", password="password123")

    org_a = Organization.objects.create(name="Org 35 A", created_by=owner_a)
    org_b = Organization.objects.create(name="Org 35 B", created_by=owner_b)

    OrganizationMembership.objects.create(
        organization=org_a, user=owner_a,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org_b, user=owner_b,
        role=OrganizationMembership.Role.OWNER
    )

    project_b = Project.objects.create(
        organization=org_b, name="Foreign project",
        project_key="PROJ35B", created_by=owner_b
    )

    client = APIClient()
    client.force_authenticate(user=owner_a)

    response = client.post(
        reverse("task-create", kwargs={
            "org_id": org_a.id,
            "project_id": project_b.id
        }),
        {"title": "Unauthorized task"},
        format="json"
    )

    assert response.status_code == 404
    assert not Task.objects.filter(project=project_b).exists()


# 36. Project Manager cannot assign a task to an organization member
# who is not a member of the project
def test_manager_cannot_assign_task_to_non_project_member():
    owner = User.objects.create_user(email="owner36@test.com", password="password123")
    manager = User.objects.create_user(email="manager36@test.com", password="password123")
    org_member = User.objects.create_user(email="orgmember36@test.com", password="password123")

    org = Organization.objects.create(name="Org 36", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager,
        role=OrganizationMembership.Role.MEMBER
    )
    OrganizationMembership.objects.create(
        organization=org, user=org_member,
        role=OrganizationMembership.Role.MEMBER
    )

    project = Project.objects.create(
        organization=org, name="Project 36",
        project_key="PROJ36", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project, user=manager,
        role=ProjectMembership.Role.MANAGER, added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Assignment task",
        reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.patch(
        reverse("task-update", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"assignee_id": org_member.id},
        format="json"
    )

    assert response.status_code == 400

    task.refresh_from_db()
    assert task.assignee is None


# 37. Project Manager cannot assign a task to a user
# belonging to another organization
def test_manager_cannot_assign_task_to_foreign_organization_user():
    owner = User.objects.create_user(email="owner37@test.com", password="password123")
    manager = User.objects.create_user(email="manager37@test.com", password="password123")
    foreign_user = User.objects.create_user(email="foreign37@test.com", password="password123")

    org = Organization.objects.create(name="Org 37", created_by=owner)
    foreign_org = Organization.objects.create(name="Foreign Org 37", created_by=foreign_user)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager,
        role=OrganizationMembership.Role.MEMBER
    )
    OrganizationMembership.objects.create(
        organization=foreign_org, user=foreign_user,
        role=OrganizationMembership.Role.OWNER
    )

    project = Project.objects.create(
        organization=org, name="Project 37",
        project_key="PROJ37", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project, user=manager,
        role=ProjectMembership.Role.MANAGER, added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Assignment task",
        reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.patch(
        reverse("task-update", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"assignee_id": foreign_user.id},
        format="json"
    )

    assert response.status_code == 400

    task.refresh_from_db()
    assert task.assignee is None


# 38. Project Manager can remove an existing task assignee
def test_manager_can_remove_task_assignee():
    owner = User.objects.create_user(email="owner38@test.com", password="password123")
    manager = User.objects.create_user(email="manager38@test.com", password="password123")
    member = User.objects.create_user(email="member38@test.com", password="password123")

    org = Organization.objects.create(name="Org 38", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager,
        role=OrganizationMembership.Role.MEMBER
    )
    OrganizationMembership.objects.create(
        organization=org, user=member,
        role=OrganizationMembership.Role.MEMBER
    )

    project = Project.objects.create(
        organization=org, name="Project 38",
        project_key="PROJ38", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project, user=manager,
        role=ProjectMembership.Role.MANAGER, added_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member,
        role=ProjectMembership.Role.MEMBER, added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Assignment task",
        reporter=owner, assignee=member
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.patch(
        reverse("task-update", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"assignee_id": None},
        format="json"
    )

    assert response.status_code == 200

    task.refresh_from_db()
    assert task.assignee is None


# 39. Project Manager can assign a task to an eligible project member
def test_manager_can_assign_task_to_project_member():
    owner = User.objects.create_user(email="owner39@test.com", password="password123")
    manager = User.objects.create_user(email="manager39@test.com", password="password123")
    member = User.objects.create_user(email="member39@test.com", password="password123")

    org = Organization.objects.create(name="Org 39", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager,
        role=OrganizationMembership.Role.MEMBER
    )
    OrganizationMembership.objects.create(
        organization=org, user=member,
        role=OrganizationMembership.Role.MEMBER
    )

    project = Project.objects.create(
        organization=org, name="Project 39",
        project_key="PROJ39", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project, user=manager,
        role=ProjectMembership.Role.MANAGER, added_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member,
        role=ProjectMembership.Role.MEMBER, added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Assignment task",
        reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.patch(
        reverse("task-update", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"assignee_id": member.id},
        format="json"
    )

    assert response.status_code == 200

    task.refresh_from_db()
    assert task.assignee_id == member.id


# 40. Regular project member cannot remove an assignee
def test_regular_member_cannot_remove_task_assignee():
    owner = User.objects.create_user(email="owner40@test.com", password="password123")
    manager = User.objects.create_user(email="manager40@test.com", password="password123")
    assignee = User.objects.create_user(email="assignee40@test.com", password="password123")

    org = Organization.objects.create(name="Org 40", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )
    OrganizationMembership.objects.create(
        organization=org, user=manager,
        role=OrganizationMembership.Role.MEMBER
    )
    OrganizationMembership.objects.create(
        organization=org, user=assignee,
        role=OrganizationMembership.Role.MEMBER
    )

    project = Project.objects.create(
        organization=org, name="Project 40",
        project_key="PROJ40", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project, user=manager,
        role=ProjectMembership.Role.MANAGER, added_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=assignee,
        role=ProjectMembership.Role.MEMBER, added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Assignment task",
        reporter=owner, assignee=assignee
    )

    client = APIClient()
    client.force_authenticate(user=assignee)

    response = client.patch(
        reverse("task-update", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"assignee_id": None},
        format="json"
    )

    assert response.status_code == 400

    task.refresh_from_db()
    assert task.assignee_id == assignee.id

# 41. Task creation fails when the required title is missing
def test_task_creation_requires_title():
    owner = User.objects.create_user(email="owner41@test.com", password="password123")

    org = Organization.objects.create(name="Org 41", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )

    project = Project.objects.create(
        organization=org, name="Project 41",
        project_key="PROJ41", created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.post(
        reverse("task-create", kwargs={
            "org_id": org.id,
            "project_id": project.id
        }),
        {"description": "Task without a title"},
        format="json"
    )

    assert response.status_code == 400
    assert not Task.objects.filter(project=project).exists()


# 42. Invalid task priority is rejected
def test_task_creation_rejects_invalid_priority():
    owner = User.objects.create_user(email="owner42@test.com", password="password123")

    org = Organization.objects.create(name="Org 42", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )

    project = Project.objects.create(
        organization=org, name="Project 42",
        project_key="PROJ42", created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.post(
        reverse("task-create", kwargs={
            "org_id": org.id,
            "project_id": project.id
        }),
        {
            "title": "Invalid priority task",
            "priority": "SUPER_HIGH"
        },
        format="json"
    )

    assert response.status_code == 400
    assert not Task.objects.filter(project=project).exists()


# 43. Client cannot choose the reporter during task creation
def test_task_creation_uses_authenticated_user_as_reporter():
    owner = User.objects.create_user(email="owner43@test.com", password="password123")
    another_user = User.objects.create_user(email="another43@test.com", password="password123")

    org = Organization.objects.create(name="Org 43", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )

    project = Project.objects.create(
        organization=org, name="Project 43",
        project_key="PROJ43", created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.post(
        reverse("task-create", kwargs={
            "org_id": org.id,
            "project_id": project.id
        }),
        {
            "title": "Reporter validation task",
            "reporter": another_user.id
        },
        format="json"
    )

    assert response.status_code == 201

    task = Task.objects.get(project=project, title="Reporter validation task")
    assert task.reporter_id == owner.id


# 44. Client cannot choose the project during task creation
def test_task_creation_uses_project_from_url():
    owner = User.objects.create_user(email="owner44@test.com", password="password123")

    org = Organization.objects.create(name="Org 44", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )

    project_a = Project.objects.create(
        organization=org, name="Project A",
        project_key="PROJ44A", created_by=owner
    )
    project_b = Project.objects.create(
        organization=org, name="Project B",
        project_key="PROJ44B", created_by=owner
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.post(
        reverse("task-create", kwargs={
            "org_id": org.id,
            "project_id": project_a.id
        }),
        {
            "title": "Project validation task",
            "project": project_b.id
        },
        format="json"
    )

    assert response.status_code == 201

    task = Task.objects.get(title="Project validation task")
    assert task.project_id == project_a.id


# 45. Client cannot change task status through the update endpoint
def test_task_update_cannot_change_status():
    owner = User.objects.create_user(email="owner45@test.com", password="password123")

    org = Organization.objects.create(name="Org 45", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )

    project = Project.objects.create(
        organization=org, name="Project 45",
        project_key="PROJ45", created_by=owner
    )

    task = Task.objects.create(
        project=project,
        title="Status protection task",
        reporter=owner,
        status=Task.Status.TODO
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.patch(
        reverse("task-update", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"status": Task.Status.DONE},
        format="json"
    )

    assert response.status_code == 200

    task.refresh_from_db()
    assert task.status == Task.Status.TODO

# 46. Search tasks by title
def test_task_list_searches_by_title():
    owner = User.objects.create_user(email="owner46@test.com", password="password123")

    org = Organization.objects.create(name="Org 46", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )

    project = Project.objects.create(
        organization=org, name="Project 46",
        project_key="PROJ46", created_by=owner
    )

    Task.objects.create(
        project=project, title="Database migration",
        reporter=owner
    )
    Task.objects.create(
        project=project, title="Frontend testing",
        reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.get(
        reverse("task-list", kwargs={
            "org_id": org.id,
            "project_id": project.id
        }),
        {"search": "Database"}
    )

    assert response.status_code == 200
    assert response.data["count"] == 1
    assert response.data["results"][0]["title"] == "Database migration"


# 47. Search tasks by description
def test_task_list_searches_by_description():
    owner = User.objects.create_user(email="owner47@test.com", password="password123")

    org = Organization.objects.create(name="Org 47", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )

    project = Project.objects.create(
        organization=org, name="Project 47",
        project_key="PROJ47", created_by=owner
    )

    Task.objects.create(
        project=project,
        title="Task one",
        description="Configure PostgreSQL database",
        reporter=owner
    )
    Task.objects.create(
        project=project,
        title="Task two",
        description="Prepare frontend screens",
        reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.get(
        reverse("task-list", kwargs={
            "org_id": org.id,
            "project_id": project.id
        }),
        {"search": "PostgreSQL"}
    )

    assert response.status_code == 200
    assert response.data["count"] == 1
    assert response.data["results"][0]["title"] == "Task one"


# 48. Order tasks by title ascending
def test_task_list_orders_by_title_ascending():
    owner = User.objects.create_user(email="owner48@test.com", password="password123")

    org = Organization.objects.create(name="Org 48", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )

    project = Project.objects.create(
        organization=org, name="Project 48",
        project_key="PROJ48", created_by=owner
    )

    Task.objects.create(project=project, title="Zebra task", reporter=owner)
    Task.objects.create(project=project, title="Apple task", reporter=owner)
    Task.objects.create(project=project, title="Mango task", reporter=owner)

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.get(
        reverse("task-list", kwargs={
            "org_id": org.id,
            "project_id": project.id
        }),
        {"ordering": "title"}
    )

    assert response.status_code == 200

    titles = [task["title"] for task in response.data["results"]]
    assert titles == ["Apple task", "Mango task", "Zebra task"]


# 49. Order tasks by title descending
def test_task_list_orders_by_title_descending():
    owner = User.objects.create_user(email="owner49@test.com", password="password123")

    org = Organization.objects.create(name="Org 49", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )

    project = Project.objects.create(
        organization=org, name="Project 49",
        project_key="PROJ49", created_by=owner
    )

    Task.objects.create(project=project, title="Apple task", reporter=owner)
    Task.objects.create(project=project, title="Mango task", reporter=owner)
    Task.objects.create(project=project, title="Zebra task", reporter=owner)

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.get(
        reverse("task-list", kwargs={
            "org_id": org.id,
            "project_id": project.id
        }),
        {"ordering": "-title"}
    )

    assert response.status_code == 200

    titles = [task["title"] for task in response.data["results"]]
    assert titles == ["Zebra task", "Mango task", "Apple task"]


# 50. Task search must remain scoped to the requested project
def test_task_search_does_not_return_tasks_from_another_project():
    owner = User.objects.create_user(email="owner50@test.com", password="password123")

    org = Organization.objects.create(name="Org 50", created_by=owner)

    OrganizationMembership.objects.create(
        organization=org, user=owner,
        role=OrganizationMembership.Role.OWNER
    )

    project_a = Project.objects.create(
        organization=org, name="Project A",
        project_key="PROJ50A", created_by=owner
    )
    project_b = Project.objects.create(
        organization=org, name="Project B",
        project_key="PROJ50B", created_by=owner
    )

    Task.objects.create(
        project=project_a,
        title="Database implementation",
        reporter=owner
    )
    Task.objects.create(
        project=project_b,
        title="Database testing",
        reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=owner)

    response = client.get(
        reverse("task-list", kwargs={
            "org_id": org.id,
            "project_id": project_a.id
        }),
        {"search": "Database"}
    )

    assert response.status_code == 200
    assert response.data["count"] == 1
    assert response.data["results"][0]["title"] == "Database implementation"


# 51. Filter tasks by status
def test_project_member_can_filter_tasks_by_status():
    owner = User.objects.create_user(email="owner51@example.com", password="pass123")
    member = User.objects.create_user(email="member51@example.com", password="pass123")

    org = Organization.objects.create(name="Org 51", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org, name="Project 51",
        project_key="P51", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    Task.objects.create(
        project=project, title="Task TODO",
        reporter=owner, status=Task.Status.TODO
    )
    Task.objects.create(
        project=project, title="Task DONE",
        reporter=owner, status=Task.Status.DONE
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse("task-list", kwargs={
            "org_id": org.id,
            "project_id": project.id
        }),
        {"status": "DONE"}
    )

    assert response.status_code == 200
    assert response.data["count"] == 1
    assert response.data["results"][0]["title"] == "Task DONE"


# 52. Filter tasks by priority
def test_project_member_can_filter_tasks_by_priority():
    owner = User.objects.create_user(email="owner52@example.com", password="pass123")
    member = User.objects.create_user(email="member52@example.com", password="pass123")

    org = Organization.objects.create(name="Org 52", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org, name="Project 52",
        project_key="P52", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    Task.objects.create(
        project=project, title="Low Priority",
        reporter=owner, priority=Task.Priority.LOW
    )
    Task.objects.create(
        project=project, title="Urgent Priority",
        reporter=owner, priority=Task.Priority.URGENT
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse("task-list", kwargs={
            "org_id": org.id,
            "project_id": project.id
        }),
        {"priority": "URGENT"}
    )

    assert response.status_code == 200
    assert response.data["count"] == 1
    assert response.data["results"][0]["title"] == "Urgent Priority"


# 53. Filter tasks by assignee
def test_project_member_can_filter_tasks_by_assignee():
    owner = User.objects.create_user(email="owner53@example.com", password="pass123")
    member = User.objects.create_user(email="member53@example.com", password="pass123")
    another_member = User.objects.create_user(
        email="another53@example.com", password="pass123"
    )

    org = Organization.objects.create(name="Org 53", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=another_member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org, name="Project 53",
        project_key="P53", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=another_member, role="MEMBER", added_by=owner
    )

    Task.objects.create(
        project=project, title="Assigned to Member",
        reporter=owner, assignee=member
    )
    Task.objects.create(
        project=project, title="Assigned to Another",
        reporter=owner, assignee=another_member
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse("task-list", kwargs={
            "org_id": org.id,
            "project_id": project.id
        }),
        {"assignee": member.id}
    )

    assert response.status_code == 200
    assert response.data["count"] == 1
    assert response.data["results"][0]["title"] == "Assigned to Member"


# 54. Filter tasks by reporter
def test_project_member_can_filter_tasks_by_reporter():
    owner = User.objects.create_user(email="owner54@example.com", password="pass123")
    member = User.objects.create_user(email="member54@example.com", password="pass123")

    org = Organization.objects.create(name="Org 54", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org, name="Project 54",
        project_key="P54", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    Task.objects.create(
        project=project, title="Reported by Owner", reporter=owner
    )
    Task.objects.create(
        project=project, title="Reported by Member", reporter=member
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse("task-list", kwargs={
            "org_id": org.id,
            "project_id": project.id
        }),
        {"reporter": owner.id}
    )

    assert response.status_code == 200
    assert response.data["count"] == 1
    assert response.data["results"][0]["title"] == "Reported by Owner"


# 55. Filter tasks by due date
def test_project_member_can_filter_tasks_by_due_date():
    from datetime import date

    owner = User.objects.create_user(email="owner55@example.com", password="pass123")
    member = User.objects.create_user(email="member55@example.com", password="pass123")

    org = Organization.objects.create(name="Org 55", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org, name="Project 55",
        project_key="P55", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    Task.objects.create(
        project=project, title="Earlier Due Date",
        reporter=owner, due_date=date(2026, 12, 5)
    )
    Task.objects.create(
        project=project, title="Later Due Date",
        reporter=owner, due_date=date(2026, 12, 15)
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse("task-list", kwargs={
            "org_id": org.id,
            "project_id": project.id
        }),
        {"due_before": "2026-12-10"}
    )

    assert response.status_code == 200
    assert response.data["count"] == 1
    assert response.data["results"][0]["title"] == "Earlier Due Date"

# 56. Assigned project member can transition TODO to IN_PROGRESS
def test_assigned_member_can_transition_todo_to_in_progress():
    owner = User.objects.create_user(email="owner56@example.com", password="pass123")
    member = User.objects.create_user(email="member56@example.com", password="pass123")

    org = Organization.objects.create(name="Org 56", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org, name="Project 56",
        project_key="P56", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(
        project=project,
        title="Transition Task",
        reporter=owner,
        assignee=member,
        status=Task.Status.TODO
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("task-transition", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"to_status": Task.Status.IN_PROGRESS}
    )

    task.refresh_from_db()

    assert response.status_code == 200
    assert task.status == Task.Status.IN_PROGRESS
    assert task.completed_at is None


# 57. Assigned project member can transition IN_PROGRESS to DONE
def test_assigned_member_can_complete_task():
    owner = User.objects.create_user(email="owner57@example.com", password="pass123")
    member = User.objects.create_user(email="member57@example.com", password="pass123")

    org = Organization.objects.create(name="Org 57", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org, name="Project 57",
        project_key="P57", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(
        project=project,
        title="Complete Task",
        reporter=owner,
        assignee=member,
        status=Task.Status.IN_PROGRESS
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("task-transition", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"to_status": Task.Status.DONE}
    )

    task.refresh_from_db()

    assert response.status_code == 200
    assert task.status == Task.Status.DONE
    assert task.completed_at is not None


# 58. Invalid transition from TODO directly to DONE is rejected
def test_invalid_task_transition_is_rejected():
    owner = User.objects.create_user(email="owner58@example.com", password="pass123")
    member = User.objects.create_user(email="member58@example.com", password="pass123")

    org = Organization.objects.create(name="Org 58", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org, name="Project 58",
        project_key="P58", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(
        project=project,
        title="Invalid Transition Task",
        reporter=owner,
        assignee=member,
        status=Task.Status.TODO
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("task-transition", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"to_status": Task.Status.DONE}
    )

    task.refresh_from_db()

    assert response.status_code == 400
    assert task.status == Task.Status.TODO
    assert task.completed_at is None


# 59. Non-assigned project member cannot transition another member's task
def test_non_assigned_member_cannot_transition_task():
    owner = User.objects.create_user(email="owner59@example.com", password="pass123")
    assignee = User.objects.create_user(email="assignee59@example.com", password="pass123")
    another_member = User.objects.create_user(
        email="another59@example.com", password="pass123"
    )

    org = Organization.objects.create(name="Org 59", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        organization=org, user=assignee, role="MEMBER"
    )
    OrganizationMembership.objects.create(
        organization=org, user=another_member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org, name="Project 59",
        project_key="P59", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=assignee, role="MEMBER", added_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=another_member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(
        project=project,
        title="Assigned Task",
        reporter=owner,
        assignee=assignee,
        status=Task.Status.TODO
    )

    client = APIClient()
    client.force_authenticate(user=another_member)

    response = client.post(
        reverse("task-transition", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"to_status": Task.Status.IN_PROGRESS}
    )

    task.refresh_from_db()

    assert response.status_code == 403
    assert task.status == Task.Status.TODO


# 60. Regular assigned member cannot reopen a completed task
def test_assigned_member_cannot_reopen_completed_task():
    from django.utils import timezone

    owner = User.objects.create_user(email="owner60@example.com", password="pass123")
    member = User.objects.create_user(email="member60@example.com", password="pass123")

    org = Organization.objects.create(name="Org 60", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org, name="Project 60",
        project_key="P60", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(
        project=project,
        title="Completed Task",
        reporter=owner,
        assignee=member,
        status=Task.Status.DONE,
        completed_at=timezone.now()
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("task-transition", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"to_status": Task.Status.IN_PROGRESS}
    )

    task.refresh_from_db()

    assert response.status_code == 403
    assert task.status == Task.Status.DONE
    assert task.completed_at is not None


# 61. Assigned member can transition IN_PROGRESS to IN_REVIEW
def test_assigned_member_can_move_task_to_in_review():
    owner = User.objects.create_user(email="owner61@example.com", password="pass123")
    member = User.objects.create_user(email="member61@example.com", password="pass123")

    org = Organization.objects.create(name="Org 61", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 61",
        project_key="P61", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Review Task",
        reporter=owner, assignee=member,
        status=Task.Status.IN_PROGRESS
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("task-transition", kwargs={
            "org_id": org.id, "project_id": project.id, "task_id": task.id
        }),
        {"to_status": Task.Status.IN_REVIEW}
    )

    task.refresh_from_db()

    assert response.status_code == 200
    assert task.status == Task.Status.IN_REVIEW


# 62. Assigned member can transition IN_REVIEW to BLOCKED
def test_assigned_member_can_move_task_to_blocked():
    owner = User.objects.create_user(email="owner62@example.com", password="pass123")
    member = User.objects.create_user(email="member62@example.com", password="pass123")

    org = Organization.objects.create(name="Org 62", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 62",
        project_key="P62", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Blocked Task",
        reporter=owner, assignee=member,
        status=Task.Status.IN_REVIEW
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("task-transition", kwargs={
            "org_id": org.id, "project_id": project.id, "task_id": task.id
        }),
        {"to_status": Task.Status.BLOCKED}
    )

    task.refresh_from_db()

    assert response.status_code == 200
    assert task.status == Task.Status.BLOCKED


# 63. Assigned member can transition BLOCKED to TODO
def test_assigned_member_can_move_blocked_task_to_todo():
    owner = User.objects.create_user(email="owner63@example.com", password="pass123")
    member = User.objects.create_user(email="member63@example.com", password="pass123")

    org = Organization.objects.create(name="Org 63", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 63",
        project_key="P63", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Unblock Task",
        reporter=owner, assignee=member,
        status=Task.Status.BLOCKED
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("task-transition", kwargs={
            "org_id": org.id, "project_id": project.id, "task_id": task.id
        }),
        {"to_status": Task.Status.TODO}
    )

    task.refresh_from_db()

    assert response.status_code == 200
    assert task.status == Task.Status.TODO


# 64. Project manager can reopen a completed task and completed_at is cleared
def test_project_manager_can_reopen_completed_task():
    from django.utils import timezone

    owner = User.objects.create_user(email="owner64@example.com", password="pass123")
    manager = User.objects.create_user(email="manager64@example.com", password="pass123")

    org = Organization.objects.create(name="Org 64", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=manager, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 64",
        project_key="P64", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=manager, role="MANAGER", added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Reopen Task",
        reporter=owner, assignee=manager,
        status=Task.Status.DONE,
        completed_at=timezone.now()
    )

    client = APIClient()
    client.force_authenticate(user=manager)

    response = client.post(
        reverse("task-transition", kwargs={
            "org_id": org.id, "project_id": project.id, "task_id": task.id
        }),
        {"to_status": Task.Status.TODO}
    )

    task.refresh_from_db()

    assert response.status_code == 200
    assert task.status == Task.Status.TODO
    assert task.completed_at is None


# 65. Assigned member cannot transition an unassigned task
def test_member_cannot_transition_unassigned_task():
    owner = User.objects.create_user(email="owner65@example.com", password="pass123")
    member = User.objects.create_user(email="member65@example.com", password="pass123")

    org = Organization.objects.create(name="Org 65", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 65",
        project_key="P65", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Unassigned Task",
        reporter=owner, assignee=None,
        status=Task.Status.TODO
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("task-transition", kwargs={
            "org_id": org.id, "project_id": project.id, "task_id": task.id
        }),
        {"to_status": Task.Status.IN_PROGRESS}
    )

    task.refresh_from_db()

    assert response.status_code == 403
    assert task.status == Task.Status.TODO











