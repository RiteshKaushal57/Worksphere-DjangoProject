from .models import ActivityLog


def create_activity(
    organization,
    action,
    summary,
    actor=None,
    project=None,
    task=None,
    metadata=None
):

    if project and project.organization_id != organization.id:
        raise ValueError(
            "The project does not belong to this organization."
        )

    if task and task.project.organization_id != organization.id:
        raise ValueError(
            "The task does not belong to this organization."
        )

    if task and project and task.project_id != project.id:
        raise ValueError(
            "The task does not belong to this project."
        )

    return ActivityLog.objects.create(
        organization=organization,
        project=project,
        task=task,
        actor=actor,
        action=action,
        summary=summary,
        metadata=metadata or {}
    )