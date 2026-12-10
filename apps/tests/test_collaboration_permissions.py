import pytest

from django.urls import reverse
from django.contrib.auth import get_user_model

from rest_framework.test import APIClient

from apps.organizations.models import Organization, OrganizationMembership
from apps.projects.models import Project, ProjectMembership
from apps.tasks.models import Task
from apps.collaboration.models import Comment, Attachment, ActivityLog

User = get_user_model()

pytestmark = pytest.mark.django_db

# 1. Project member can create a comment
def test_project_member_can_create_comment():
    owner = User.objects.create_user(email="owner1@example.com", password="pass123")
    member = User.objects.create_user(email="member1@example.com", password="pass123")

    org = Organization.objects.create(name="Org 1", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org, name="Project 1",
        project_key="C1", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Task 1", reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("comment-list-create", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"body": "This is a test comment."}
    )

    assert response.status_code == 201
    assert Comment.objects.filter(
        task=task, author=member,
        body="This is a test comment."
    ).exists()


# 2. Comment author is always the authenticated user
def test_comment_author_is_authenticated_user():
    owner = User.objects.create_user(email="owner2@example.com", password="pass123")
    member = User.objects.create_user(email="member2@example.com", password="pass123")

    org = Organization.objects.create(name="Org 2", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org, name="Project 2",
        project_key="C2", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Task 2", reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("comment-list-create", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {
            "body": "My comment.",
            "author": owner.id
        }
    )

    assert response.status_code == 201

    comment = Comment.objects.get(task=task)
    assert comment.author == member


# 3. Non-project member cannot create a comment
def test_non_project_member_cannot_create_comment():
    owner = User.objects.create_user(email="owner3@example.com", password="pass123")
    member = User.objects.create_user(email="member3@example.com", password="pass123")

    org = Organization.objects.create(name="Org 3", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org, name="Project 3",
        project_key="C3", created_by=owner
    )

    task = Task.objects.create(
        project=project, title="Task 3", reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("comment-list-create", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"body": "Unauthorized comment."}
    )

    assert response.status_code == 403
    assert Comment.objects.filter(task=task).count() == 0


# 4. Project member can list task comments
def test_project_member_can_list_task_comments():
    owner = User.objects.create_user(email="owner4@example.com", password="pass123")
    member = User.objects.create_user(email="member4@example.com", password="pass123")

    org = Organization.objects.create(name="Org 4", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org, name="Project 4",
        project_key="C4", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Task 4", reporter=owner
    )

    Comment.objects.create(
        task=task, author=owner, body="First comment"
    )
    Comment.objects.create(
        task=task, author=member, body="Second comment"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse("comment-list-create", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        })
    )

    assert response.status_code == 200
    assert len(response.data) == 2


# 5. Non-project member cannot list task comments
def test_non_project_member_cannot_list_task_comments():
    owner = User.objects.create_user(email="owner5@example.com", password="pass123")
    member = User.objects.create_user(email="member5@example.com", password="pass123")

    org = Organization.objects.create(name="Org 5", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org, name="Project 5",
        project_key="C5", created_by=owner
    )

    task = Task.objects.create(
        project=project, title="Task 5", reporter=owner
    )

    Comment.objects.create(
        task=task, author=owner, body="Private comment"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse("comment-list-create", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        })
    )

    assert response.status_code == 403

# 6. Comment author can update their own comment
def test_comment_author_can_update_own_comment():
    owner = User.objects.create_user(email="owner6@example.com", password="pass123")
    member = User.objects.create_user(email="member6@example.com", password="pass123")

    org = Organization.objects.create(name="Org 6", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 6", project_key="C6", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(project=project, title="Task 6", reporter=owner)
    comment = Comment.objects.create(
        task=task, author=member, body="Original comment"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.patch(
        reverse("comment-update", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id,
            "pk": comment.id
        }),
        {"body": "Updated comment"}
    )

    comment.refresh_from_db()

    assert response.status_code == 200
    assert comment.body == "Updated comment"
    assert comment.is_edited is True


# 7. User cannot update another user's comment
def test_user_cannot_update_another_users_comment():
    owner = User.objects.create_user(email="owner7@example.com", password="pass123")
    member = User.objects.create_user(email="member7@example.com", password="pass123")
    another_member = User.objects.create_user(
        email="another7@example.com", password="pass123"
    )

    org = Organization.objects.create(name="Org 7", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")
    OrganizationMembership.objects.create(
        organization=org, user=another_member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org, name="Project 7", project_key="C7", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=another_member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(project=project, title="Task 7", reporter=owner)
    comment = Comment.objects.create(
        task=task, author=member, body="Member's comment"
    )

    client = APIClient()
    client.force_authenticate(user=another_member)

    response = client.patch(
        reverse("comment-update", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id,
            "pk": comment.id
        }),
        {"body": "Trying to modify another comment"}
    )

    comment.refresh_from_db()

    assert response.status_code == 404
    assert comment.body == "Member's comment"


# 8. Comment author can delete their own comment
def test_comment_author_can_delete_own_comment():
    owner = User.objects.create_user(email="owner8@example.com", password="pass123")
    member = User.objects.create_user(email="member8@example.com", password="pass123")

    org = Organization.objects.create(name="Org 8", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 8", project_key="C8", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(project=project, title="Task 8", reporter=owner)
    comment = Comment.objects.create(
        task=task, author=member, body="Comment to delete"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.delete(
        reverse("comment-delete", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id,
            "pk": comment.id
        })
    )

    assert response.status_code == 204
    assert not Comment.objects.filter(id=comment.id).exists()


# 9. User cannot delete another user's comment
def test_user_cannot_delete_another_users_comment():
    owner = User.objects.create_user(email="owner9@example.com", password="pass123")
    member = User.objects.create_user(email="member9@example.com", password="pass123")
    another_member = User.objects.create_user(
        email="another9@example.com", password="pass123"
    )

    org = Organization.objects.create(name="Org 9", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")
    OrganizationMembership.objects.create(
        organization=org, user=another_member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org, name="Project 9", project_key="C9", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=another_member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(project=project, title="Task 9", reporter=owner)
    comment = Comment.objects.create(
        task=task, author=member, body="Protected comment"
    )

    client = APIClient()
    client.force_authenticate(user=another_member)

    response = client.delete(
        reverse("comment-delete", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id,
            "pk": comment.id
        })
    )

    assert response.status_code == 404
    assert Comment.objects.filter(id=comment.id).exists()


# 10. User from another organization cannot access task comments
def test_foreign_organization_user_cannot_access_comments():
    owner = User.objects.create_user(email="owner10@example.com", password="pass123")
    foreign_user = User.objects.create_user(
        email="foreign10@example.com", password="pass123"
    )

    org = Organization.objects.create(name="Org 10", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")

    foreign_org = Organization.objects.create(
        name="Foreign Org 10", created_by=foreign_user
    )
    OrganizationMembership.objects.create(
        organization=foreign_org, user=foreign_user, role="ADMIN"
    )

    project = Project.objects.create(
        organization=org, name="Project 10", project_key="C10", created_by=owner
    )

    task = Task.objects.create(project=project, title="Task 10", reporter=owner)
    Comment.objects.create(
        task=task, author=owner, body="Organization-private comment"
    )

    client = APIClient()
    client.force_authenticate(user=foreign_user)

    response = client.get(
        reverse("comment-list-create", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        })
    )

    assert response.status_code == 403   

# 11. Project member can list task attachments
def test_project_member_can_list_task_attachments():
    owner = User.objects.create_user(email="owner11@example.com", password="pass123")
    member = User.objects.create_user(email="member11@example.com", password="pass123")

    org = Organization.objects.create(name="Org 11", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 11", project_key="C11", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(project=project, title="Task 11", reporter=owner)

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse("attachment-list-create", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        })
    )

    assert response.status_code == 200
    assert response.data == []


# 12. Non-project member cannot list task attachments
def test_non_project_member_cannot_list_task_attachments():
    owner = User.objects.create_user(email="owner12@example.com", password="pass123")
    member = User.objects.create_user(email="member12@example.com", password="pass123")

    org = Organization.objects.create(name="Org 12", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 12", project_key="C12", created_by=owner
    )
    task = Task.objects.create(project=project, title="Task 12", reporter=owner)

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse("attachment-list-create", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        })
    )

    assert response.status_code == 403


# 13. Project member can upload a valid attachment
def test_project_member_can_upload_attachment():
    from django.core.files.uploadedfile import SimpleUploadedFile

    owner = User.objects.create_user(email="owner13@example.com", password="pass123")
    member = User.objects.create_user(email="member13@example.com", password="pass123")

    org = Organization.objects.create(name="Org 13", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 13", project_key="C13", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(project=project, title="Task 13", reporter=owner)

    uploaded_file = SimpleUploadedFile(
        "requirements.txt",
        b"Project requirements",
        content_type="text/plain"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("attachment-list-create", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"file": uploaded_file},
        format="multipart"
    )

    assert response.status_code == 201

    attachment = Attachment.objects.get(task=task)

    assert attachment.uploaded_by == member
    assert attachment.original_filename == "requirements.txt"
    assert attachment.size_bytes == len(b"Project requirements")


# 14. Uploading an attachment creates an activity log
def test_attachment_upload_creates_activity_log():
    from django.core.files.uploadedfile import SimpleUploadedFile
    from apps.collaboration.models import ActivityLog

    owner = User.objects.create_user(email="owner14@example.com", password="pass123")
    member = User.objects.create_user(email="member14@example.com", password="pass123")

    org = Organization.objects.create(name="Org 14", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 14", project_key="C14", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(project=project, title="Task 14", reporter=owner)

    uploaded_file = SimpleUploadedFile(
        "notes.txt", b"Some notes", content_type="text/plain"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("attachment-list-create", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"file": uploaded_file},
        format="multipart"
    )

    assert response.status_code == 201

    activity = ActivityLog.objects.get(
        task=task,
        action=ActivityLog.Action.ATTACHMENT_UPLOADED
    )

    assert activity.actor == member


# 15. Uploading a file with an unsupported extension is rejected
def test_attachment_upload_rejects_unsupported_extension():
    from django.core.files.uploadedfile import SimpleUploadedFile

    owner = User.objects.create_user(email="owner15@example.com", password="pass123")
    member = User.objects.create_user(email="member15@example.com", password="pass123")

    org = Organization.objects.create(name="Org 15", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 15", project_key="C15", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(project=project, title="Task 15", reporter=owner)

    uploaded_file = SimpleUploadedFile(
        "malicious.exe",
        b"some content",
        content_type="application/octet-stream"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("attachment-list-create", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"file": uploaded_file},
        format="multipart"
    )

    assert response.status_code == 400
    assert Attachment.objects.filter(task=task).count() == 0


# 16. Non-project member cannot upload an attachment
def test_non_project_member_cannot_upload_attachment():
    from django.core.files.uploadedfile import SimpleUploadedFile

    owner = User.objects.create_user(email="owner16@example.com", password="pass123")
    member = User.objects.create_user(email="member16@example.com", password="pass123")

    org = Organization.objects.create(name="Org 16", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 16", project_key="C16", created_by=owner
    )
    task = Task.objects.create(project=project, title="Task 16", reporter=owner)

    uploaded_file = SimpleUploadedFile(
        "notes.txt", b"Valid text content", content_type="text/plain"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("attachment-list-create", kwargs={
            "org_id": org.id, "project_id": project.id, "task_id": task.id
        }),
        {"file": uploaded_file},
        format="multipart"
    )

    assert response.status_code == 403
    assert Attachment.objects.filter(task=task).count() == 0


# 17. Attachment upload exceeding 10 MB is rejected
def test_attachment_upload_rejects_file_larger_than_10_mb():
    from django.core.files.uploadedfile import SimpleUploadedFile

    owner = User.objects.create_user(email="owner17@example.com", password="pass123")
    member = User.objects.create_user(email="member17@example.com", password="pass123")

    org = Organization.objects.create(name="Org 17", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 17", project_key="C17", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )
    task = Task.objects.create(project=project, title="Task 17", reporter=owner)

    uploaded_file = SimpleUploadedFile(
        "large.txt",
        b"A" * (10 * 1024 * 1024 + 1),
        content_type="text/plain"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("attachment-list-create", kwargs={
            "org_id": org.id, "project_id": project.id, "task_id": task.id
        }),
        {"file": uploaded_file},
        format="multipart"
    )

    assert response.status_code == 400
    assert Attachment.objects.filter(task=task).count() == 0


# 18. Project member can download an attachment
def test_project_member_can_download_attachment():
    from django.core.files.uploadedfile import SimpleUploadedFile
    from django.core.files.storage import default_storage

    owner = User.objects.create_user(email="owner18@example.com", password="pass123")
    member = User.objects.create_user(email="member18@example.com", password="pass123")

    org = Organization.objects.create(name="Org 18", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 18", project_key="C18", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )
    task = Task.objects.create(project=project, title="Task 18", reporter=owner)

    uploaded_file = SimpleUploadedFile(
        "download.txt", b"Download test content", content_type="text/plain"
    )

    attachment = Attachment.objects.create(
        task=task,
        uploaded_by=owner,
        file=uploaded_file,
        original_filename="download.txt",
        content_type="text/plain",
        size_bytes=len(b"Download test content")
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse("attachment-download", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id,
            "attachment_id": attachment.id
        })
    )

    assert response.status_code == 200
    assert response["Content-Disposition"].startswith("attachment;")

    attachment.file.delete(save=False)


# 19. Non-project member cannot download an attachment
def test_non_project_member_cannot_download_attachment():
    from django.core.files.uploadedfile import SimpleUploadedFile

    owner = User.objects.create_user(email="owner19@example.com", password="pass123")
    member = User.objects.create_user(email="member19@example.com", password="pass123")

    org = Organization.objects.create(name="Org 19", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 19", project_key="C19", created_by=owner
    )
    task = Task.objects.create(project=project, title="Task 19", reporter=owner)

    attachment = Attachment.objects.create(
        task=task,
        uploaded_by=owner,
        file=SimpleUploadedFile(
            "private.txt", b"Private content", content_type="text/plain"
        ),
        original_filename="private.txt",
        content_type="text/plain",
        size_bytes=len(b"Private content")
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse("attachment-download", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id,
            "attachment_id": attachment.id
        })
    )

    assert response.status_code == 403

    attachment.file.delete(save=False)


# 20. User cannot download an attachment belonging to another task
def test_user_cannot_download_attachment_from_another_task():
    from django.core.files.uploadedfile import SimpleUploadedFile

    owner = User.objects.create_user(email="owner20@example.com", password="pass123")
    member = User.objects.create_user(email="member20@example.com", password="pass123")

    org = Organization.objects.create(name="Org 20", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 20", project_key="C20", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task_one = Task.objects.create(project=project, title="Task One", reporter=owner)
    task_two = Task.objects.create(project=project, title="Task Two", reporter=owner)

    attachment = Attachment.objects.create(
        task=task_one,
        uploaded_by=owner,
        file=SimpleUploadedFile(
            "task-one.txt", b"Task one content", content_type="text/plain"
        ),
        original_filename="task-one.txt",
        content_type="text/plain",
        size_bytes=len(b"Task one content")
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse("attachment-download", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task_two.id,
            "attachment_id": attachment.id
        })
    )

    assert response.status_code == 404

    attachment.file.delete(save=False)


# 21. Project member can view task activity logs
def test_project_member_can_view_task_activity():
    owner = User.objects.create_user(email="owner21@example.com", password="pass123")
    member = User.objects.create_user(email="member21@example.com", password="pass123")

    org = Organization.objects.create(name="Org 21", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 21", project_key="C21", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(project=project, title="Task 21", reporter=owner)

    ActivityLog.objects.create(
        organization=org,
        project=project,
        task=task,
        actor=owner,
        action=ActivityLog.Action.TASK_CREATED,
        summary="Created task"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse("task-activity", kwargs={
            "org_id": org.id, "project_id": project.id, "task_id": task.id
        })
    )

    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["summary"] == "Created task"


# 22. Non-project member cannot view task activity logs
def test_non_project_member_cannot_view_task_activity():
    owner = User.objects.create_user(email="owner22@example.com", password="pass123")
    member = User.objects.create_user(email="member22@example.com", password="pass123")

    org = Organization.objects.create(name="Org 22", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 22", project_key="C22", created_by=owner
    )
    task = Task.objects.create(project=project, title="Task 22", reporter=owner)

    ActivityLog.objects.create(
        organization=org,
        project=project,
        task=task,
        actor=owner,
        action=ActivityLog.Action.TASK_CREATED,
        summary="Private activity"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse("task-activity", kwargs={
            "org_id": org.id, "project_id": project.id, "task_id": task.id
        })
    )

    assert response.status_code == 403


# 23. Activity logs are restricted to the requested task
def test_activity_list_only_returns_requested_task_activity():
    owner = User.objects.create_user(email="owner23@example.com", password="pass123")
    member = User.objects.create_user(email="member23@example.com", password="pass123")

    org = Organization.objects.create(name="Org 23", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 23", project_key="C23", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task_one = Task.objects.create(project=project, title="Task One", reporter=owner)
    task_two = Task.objects.create(project=project, title="Task Two", reporter=owner)

    ActivityLog.objects.create(
        organization=org, project=project, task=task_one, actor=owner,
        action=ActivityLog.Action.TASK_CREATED, summary="Task one activity"
    )
    ActivityLog.objects.create(
        organization=org, project=project, task=task_two, actor=owner,
        action=ActivityLog.Action.TASK_CREATED, summary="Task two activity"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse("task-activity", kwargs={
            "org_id": org.id, "project_id": project.id, "task_id": task_one.id
        })
    )

    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["summary"] == "Task one activity"


# 24. Creating a comment creates a COMMENT_ADDED activity
def test_comment_creation_creates_activity_log():
    owner = User.objects.create_user(email="owner24@example.com", password="pass123")
    member = User.objects.create_user(email="member24@example.com", password="pass123")

    org = Organization.objects.create(name="Org 24", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 24", project_key="C24", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(project=project, title="Task 24", reporter=owner)

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("comment-list-create", kwargs={
            "org_id": org.id, "project_id": project.id, "task_id": task.id
        }),
        {"body": "A new comment"}
    )

    assert response.status_code == 201

    activity = ActivityLog.objects.get(
        task=task,
        action=ActivityLog.Action.COMMENT_ADDED
    )

    assert activity.actor == member
    assert activity.metadata["comment_id"] == response.data["id"]


# 25. Activity endpoint does not allow creating activity logs directly
def test_user_cannot_create_activity_log_directly():
    owner = User.objects.create_user(email="owner25@example.com", password="pass123")
    member = User.objects.create_user(email="member25@example.com", password="pass123")

    org = Organization.objects.create(name="Org 25", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 25", project_key="C25", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(project=project, title="Task 25", reporter=owner)

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("task-activity", kwargs={
            "org_id": org.id, "project_id": project.id, "task_id": task.id
        }),
        {
            "action": ActivityLog.Action.TASK_DELETED,
            "summary": "Fake activity entry"
        }
    )

    assert response.status_code == 405
    assert not ActivityLog.objects.filter(
        task=task,
        summary="Fake activity entry"
    ).exists()


# 26. Foreign organization user cannot view task activity
def test_foreign_organization_user_cannot_view_task_activity():
    owner = User.objects.create_user(email="owner26@example.com", password="pass123")
    foreign_user = User.objects.create_user(
        email="foreign26@example.com", password="pass123"
    )

    org = Organization.objects.create(name="Org 26", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )

    foreign_org = Organization.objects.create(
        name="Foreign Org 26", created_by=foreign_user
    )
    OrganizationMembership.objects.create(
        organization=foreign_org, user=foreign_user, role="ADMIN"
    )

    project = Project.objects.create(
        organization=org, name="Project 26",
        project_key="C26", created_by=owner
    )
    task = Task.objects.create(
        project=project, title="Task 26", reporter=owner
    )

    ActivityLog.objects.create(
        organization=org,
        project=project,
        task=task,
        actor=owner,
        action=ActivityLog.Action.TASK_CREATED,
        summary="Private activity"
    )

    client = APIClient()
    client.force_authenticate(user=foreign_user)

    response = client.get(
        reverse("task-activity", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        })
    )

    assert response.status_code == 403


# 27. Foreign organization user cannot download an attachment
def test_foreign_organization_user_cannot_download_attachment():
    from django.core.files.uploadedfile import SimpleUploadedFile

    owner = User.objects.create_user(email="owner27@example.com", password="pass123")
    foreign_user = User.objects.create_user(
        email="foreign27@example.com", password="pass123"
    )

    org = Organization.objects.create(name="Org 27", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )

    foreign_org = Organization.objects.create(
        name="Foreign Org 27", created_by=foreign_user
    )
    OrganizationMembership.objects.create(
        organization=foreign_org, user=foreign_user, role="ADMIN"
    )

    project = Project.objects.create(
        organization=org, name="Project 27",
        project_key="C27", created_by=owner
    )
    task = Task.objects.create(
        project=project, title="Task 27", reporter=owner
    )

    attachment = Attachment.objects.create(
        task=task,
        uploaded_by=owner,
        file=SimpleUploadedFile(
            "private27.txt",
            b"Private attachment",
            content_type="text/plain"
        ),
        original_filename="private27.txt",
        content_type="text/plain",
        size_bytes=len(b"Private attachment")
    )

    client = APIClient()
    client.force_authenticate(user=foreign_user)

    response = client.get(
        reverse("attachment-download", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id,
            "attachment_id": attachment.id
        })
    )

    assert response.status_code == 403

    attachment.file.delete(save=False)


# 28. User cannot access comments using a mismatched project ID
def test_comment_access_rejects_mismatched_project_and_task():
    owner = User.objects.create_user(email="owner28@example.com", password="pass123")
    member = User.objects.create_user(email="member28@example.com", password="pass123")

    org = Organization.objects.create(name="Org 28", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project_one = Project.objects.create(
        organization=org, name="Project One",
        project_key="C28A", created_by=owner
    )
    project_two = Project.objects.create(
        organization=org, name="Project Two",
        project_key="C28B", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project_one, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(
        project=project_one, title="Task 28", reporter=owner
    )

    Comment.objects.create(
        task=task, author=owner, body="Private comment"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse("comment-list-create", kwargs={
            "org_id": org.id,
            "project_id": project_two.id,
            "task_id": task.id
        })
    )

    assert response.status_code == 404


# 29. Activity endpoint does not allow updating activity records
def test_user_cannot_update_activity_log_through_api():
    owner = User.objects.create_user(email="owner29@example.com", password="pass123")
    member = User.objects.create_user(email="member29@example.com", password="pass123")

    org = Organization.objects.create(name="Org 29", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org, name="Project 29",
        project_key="C29", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Task 29", reporter=owner
    )

    activity = ActivityLog.objects.create(
        organization=org,
        project=project,
        task=task,
        actor=owner,
        action=ActivityLog.Action.TASK_CREATED,
        summary="Original activity"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.put(
        reverse("task-activity", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        }),
        {"summary": "Modified activity"},
        format="json"
    )

    activity.refresh_from_db()

    assert response.status_code == 405
    assert activity.summary == "Original activity"


# 30. Activity endpoint does not allow deleting activity records
def test_user_cannot_delete_activity_log_through_api():
    owner = User.objects.create_user(email="owner30@example.com", password="pass123")
    member = User.objects.create_user(email="member30@example.com", password="pass123")

    org = Organization.objects.create(name="Org 30", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )
    OrganizationMembership.objects.create(
        organization=org, user=member, role="MEMBER"
    )

    project = Project.objects.create(
        organization=org, name="Project 30",
        project_key="C30", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(
        project=project, title="Task 30", reporter=owner
    )

    activity = ActivityLog.objects.create(
        organization=org,
        project=project,
        task=task,
        actor=owner,
        action=ActivityLog.Action.TASK_CREATED,
        summary="Protected activity"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.delete(
        reverse("task-activity", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id
        })
    )

    assert response.status_code == 405
    assert ActivityLog.objects.filter(id=activity.id).exists()


# 31. Unauthenticated user cannot list comments
def test_unauthenticated_user_cannot_list_comments():
    owner = User.objects.create_user(email="owner31@example.com", password="pass123")

    org = Organization.objects.create(name="Org 31", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )

    project = Project.objects.create(
        organization=org, name="Project 31",
        project_key="C31", created_by=owner
    )
    task = Task.objects.create(
        project=project, title="Task 31", reporter=owner
    )

    response = APIClient().get(
        reverse("comment-list-create", kwargs={
            "org_id": org.id, "project_id": project.id, "task_id": task.id
        })
    )

    assert response.status_code == 403


# 32. Unauthenticated user cannot create comments
def test_unauthenticated_user_cannot_create_comment():
    owner = User.objects.create_user(email="owner32@example.com", password="pass123")

    org = Organization.objects.create(name="Org 32", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )

    project = Project.objects.create(
        organization=org, name="Project 32",
        project_key="C32", created_by=owner
    )
    task = Task.objects.create(
        project=project, title="Task 32", reporter=owner
    )

    response = APIClient().post(
        reverse("comment-list-create", kwargs={
            "org_id": org.id, "project_id": project.id, "task_id": task.id
        }),
        {"body": "Unauthenticated comment"}
    )

    assert response.status_code == 403
    assert Comment.objects.filter(task=task).count() == 0


# 33. Unauthenticated user cannot list attachments
def test_unauthenticated_user_cannot_list_attachments():
    owner = User.objects.create_user(email="owner33@example.com", password="pass123")

    org = Organization.objects.create(name="Org 33", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )

    project = Project.objects.create(
        organization=org, name="Project 33",
        project_key="C33", created_by=owner
    )
    task = Task.objects.create(
        project=project, title="Task 33", reporter=owner
    )

    response = APIClient().get(
        reverse("attachment-list-create", kwargs={
            "org_id": org.id, "project_id": project.id, "task_id": task.id
        })
    )

    assert response.status_code == 403


# 34. Unauthenticated user cannot download attachments
def test_unauthenticated_user_cannot_download_attachment():
    from django.core.files.uploadedfile import SimpleUploadedFile

    owner = User.objects.create_user(email="owner34@example.com", password="pass123")

    org = Organization.objects.create(name="Org 34", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )

    project = Project.objects.create(
        organization=org, name="Project 34",
        project_key="C34", created_by=owner
    )
    task = Task.objects.create(
        project=project, title="Task 34", reporter=owner
    )

    attachment = Attachment.objects.create(
        task=task,
        uploaded_by=owner,
        file=SimpleUploadedFile(
            "private34.txt", b"Private content", content_type="text/plain"
        ),
        original_filename="private34.txt",
        content_type="text/plain",
        size_bytes=len(b"Private content")
    )

    response = APIClient().get(
        reverse("attachment-download", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id,
            "attachment_id": attachment.id
        })
    )

    assert response.status_code == 403

    attachment.file.delete(save=False)


# 35. Unauthenticated user cannot view activity logs
def test_unauthenticated_user_cannot_view_task_activity():
    owner = User.objects.create_user(email="owner35@example.com", password="pass123")

    org = Organization.objects.create(name="Org 35", created_by=owner)
    OrganizationMembership.objects.create(
        organization=org, user=owner, role="ADMIN"
    )

    project = Project.objects.create(
        organization=org, name="Project 35",
        project_key="C35", created_by=owner
    )
    task = Task.objects.create(
        project=project, title="Task 35", reporter=owner
    )

    ActivityLog.objects.create(
        organization=org,
        project=project,
        task=task,
        actor=owner,
        action=ActivityLog.Action.TASK_CREATED,
        summary="Task created"
    )

    response = APIClient().get(
        reverse("task-activity", kwargs={
            "org_id": org.id, "project_id": project.id, "task_id": task.id
        })
    )

    assert response.status_code == 403

# 36. Cannot create a comment using a task from another project
def test_cannot_create_comment_using_task_from_another_project():
    owner = User.objects.create_user(email="owner36@example.com", password="pass123")
    member = User.objects.create_user(email="member36@example.com", password="pass123")

    org = Organization.objects.create(name="Org 36", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project_one = Project.objects.create(
        organization=org, name="Project One",
        project_key="C36A", created_by=owner
    )
    project_two = Project.objects.create(
        organization=org, name="Project Two",
        project_key="C36B", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project_one, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(
        project=project_two, title="Foreign Task", reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("comment-list-create", kwargs={
            "org_id": org.id,
            "project_id": project_one.id,
            "task_id": task.id
        }),
        {"body": "Unauthorized comment"}
    )

    assert response.status_code == 404
    assert Comment.objects.filter(task=task).count() == 0


# 37. Cannot list attachments using a task from another project
def test_cannot_list_attachments_using_task_from_another_project():
    owner = User.objects.create_user(email="owner37@example.com", password="pass123")
    member = User.objects.create_user(email="member37@example.com", password="pass123")

    org = Organization.objects.create(name="Org 37", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project_one = Project.objects.create(
        organization=org, name="Project One",
        project_key="C37A", created_by=owner
    )
    project_two = Project.objects.create(
        organization=org, name="Project Two",
        project_key="C37B", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project_one, user=member, role="MEMBER", added_by=owner
    )

    task = Task.objects.create(
        project=project_two, title="Foreign Task", reporter=owner
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse("attachment-list-create", kwargs={
            "org_id": org.id,
            "project_id": project_one.id,
            "task_id": task.id
        })
    )

    assert response.status_code == 404


# 38. Cannot update a comment using a mismatched task ID
def test_cannot_update_comment_using_mismatched_task_id():
    owner = User.objects.create_user(email="owner38@example.com", password="pass123")
    member = User.objects.create_user(email="member38@example.com", password="pass123")

    org = Organization.objects.create(name="Org 38", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 38",
        project_key="C38", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task_one = Task.objects.create(
        project=project, title="Task One", reporter=owner
    )
    task_two = Task.objects.create(
        project=project, title="Task Two", reporter=owner
    )

    comment = Comment.objects.create(
        task=task_one, author=member, body="Original comment"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.patch(
        reverse("comment-update", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task_two.id,
            "pk": comment.id
        }),
        {"body": "Modified comment"}
    )

    comment.refresh_from_db()

    assert response.status_code == 404
    assert comment.body == "Original comment"


# 39. Cannot delete a comment using a mismatched task ID
def test_cannot_delete_comment_using_mismatched_task_id():
    owner = User.objects.create_user(email="owner39@example.com", password="pass123")
    member = User.objects.create_user(email="member39@example.com", password="pass123")

    org = Organization.objects.create(name="Org 39", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 39",
        project_key="C39", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task_one = Task.objects.create(
        project=project, title="Task One", reporter=owner
    )
    task_two = Task.objects.create(
        project=project, title="Task Two", reporter=owner
    )

    comment = Comment.objects.create(
        task=task_one, author=member, body="Protected comment"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.delete(
        reverse("comment-delete", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task_two.id,
            "pk": comment.id
        })
    )

    assert response.status_code == 404
    assert Comment.objects.filter(id=comment.id).exists()


# 40. Cannot download an attachment using a task from another project
def test_cannot_download_attachment_using_task_from_another_project():
    from django.core.files.uploadedfile import SimpleUploadedFile

    owner = User.objects.create_user(email="owner40@example.com", password="pass123")
    member = User.objects.create_user(email="member40@example.com", password="pass123")

    org = Organization.objects.create(name="Org 40", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project_one = Project.objects.create(
        organization=org, name="Project One",
        project_key="C40A", created_by=owner
    )
    project_two = Project.objects.create(
        organization=org, name="Project Two",
        project_key="C40B", created_by=owner
    )

    ProjectMembership.objects.create(
        project=project_one, user=member, role="MEMBER", added_by=owner
    )

    task_one = Task.objects.create(
        project=project_one, title="Task One", reporter=owner
    )
    task_two = Task.objects.create(
        project=project_two, title="Task Two", reporter=owner
    )

    attachment = Attachment.objects.create(
        task=task_one,
        uploaded_by=owner,
        file=SimpleUploadedFile(
            "private40.txt", b"Private content", content_type="text/plain"
        ),
        original_filename="private40.txt",
        content_type="text/plain",
        size_bytes=len(b"Private content")
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse("attachment-download", kwargs={
            "org_id": org.id,
            "project_id": project_two.id,
            "task_id": task_two.id,
            "attachment_id": attachment.id
        })
    )

    assert response.status_code == 403
    attachment.file.delete(save=False)

# 41. Comment creation rejects an empty body
def test_comment_creation_rejects_empty_body():
    owner = User.objects.create_user(email="owner41@example.com", password="pass123")
    member = User.objects.create_user(email="member41@example.com", password="pass123")

    org = Organization.objects.create(name="Org 41", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 41",
        project_key="C41", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )
    task = Task.objects.create(project=project, title="Task 41", reporter=owner)

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("comment-list-create", kwargs={
            "org_id": org.id, "project_id": project.id, "task_id": task.id
        }),
        {"body": ""}
    )

    assert response.status_code == 400
    assert Comment.objects.filter(task=task).count() == 0


# 42. Comment creation rejects a missing body
def test_comment_creation_rejects_missing_body():
    owner = User.objects.create_user(email="owner42@example.com", password="pass123")
    member = User.objects.create_user(email="member42@example.com", password="pass123")

    org = Organization.objects.create(name="Org 42", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 42",
        project_key="C42", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )
    task = Task.objects.create(project=project, title="Task 42", reporter=owner)

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.post(
        reverse("comment-list-create", kwargs={
            "org_id": org.id, "project_id": project.id, "task_id": task.id
        }),
        {}
    )

    assert response.status_code == 400
    assert Comment.objects.filter(task=task).count() == 0


# 43. User cannot change comment author through update payload
def test_comment_author_cannot_be_changed_through_update():
    owner = User.objects.create_user(email="owner43@example.com", password="pass123")
    member = User.objects.create_user(email="member43@example.com", password="pass123")

    org = Organization.objects.create(name="Org 43", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 43",
        project_key="C43", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )
    task = Task.objects.create(project=project, title="Task 43", reporter=owner)

    comment = Comment.objects.create(
        task=task, author=member, body="Original comment"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.patch(
        reverse("comment-update", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id,
            "pk": comment.id
        }),
        {
            "body": "Updated comment",
            "author": owner.id
        }
    )

    comment.refresh_from_db()

    assert response.status_code == 200
    assert comment.author == member
    assert comment.body == "Updated comment"


# 44. User cannot manually change is_edited to false
def test_comment_is_edited_field_cannot_be_manipulated():
    owner = User.objects.create_user(email="owner44@example.com", password="pass123")
    member = User.objects.create_user(email="member44@example.com", password="pass123")

    org = Organization.objects.create(name="Org 44", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 44",
        project_key="C44", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )
    task = Task.objects.create(project=project, title="Task 44", reporter=owner)

    comment = Comment.objects.create(
        task=task, author=member, body="Original comment"
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.patch(
        reverse("comment-update", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task.id,
            "pk": comment.id
        }),
        {
            "body": "Edited comment",
            "is_edited": False
        }
    )

    comment.refresh_from_db()

    assert response.status_code == 200
    assert comment.is_edited is True


# 45. Attachment listing only returns attachments for the requested task
def test_attachment_list_only_returns_requested_task_attachments():
    from django.core.files.uploadedfile import SimpleUploadedFile

    owner = User.objects.create_user(email="owner45@example.com", password="pass123")
    member = User.objects.create_user(email="member45@example.com", password="pass123")

    org = Organization.objects.create(name="Org 45", created_by=owner)
    OrganizationMembership.objects.create(organization=org, user=owner, role="ADMIN")
    OrganizationMembership.objects.create(organization=org, user=member, role="MEMBER")

    project = Project.objects.create(
        organization=org, name="Project 45",
        project_key="C45", created_by=owner
    )
    ProjectMembership.objects.create(
        project=project, user=member, role="MEMBER", added_by=owner
    )

    task_one = Task.objects.create(project=project, title="Task One", reporter=owner)
    task_two = Task.objects.create(project=project, title="Task Two", reporter=owner)

    attachment_one = Attachment.objects.create(
        task=task_one,
        uploaded_by=owner,
        file=SimpleUploadedFile(
            "first.txt", b"First file", content_type="text/plain"
        ),
        original_filename="first.txt",
        content_type="text/plain",
        size_bytes=len(b"First file")
    )

    attachment_two = Attachment.objects.create(
        task=task_two,
        uploaded_by=owner,
        file=SimpleUploadedFile(
            "second.txt", b"Second file", content_type="text/plain"
        ),
        original_filename="second.txt",
        content_type="text/plain",
        size_bytes=len(b"Second file")
    )

    client = APIClient()
    client.force_authenticate(user=member)

    response = client.get(
        reverse("attachment-list-create", kwargs={
            "org_id": org.id,
            "project_id": project.id,
            "task_id": task_one.id
        })
    )

    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["id"] == attachment_one.id

    attachment_one.file.delete(save=False)
    attachment_two.file.delete(save=False)














