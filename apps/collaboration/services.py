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
    return ActivityLog.objects.create(
        organization=organization,
        project=project,
        task=task,
        actor=actor,
        action=action,
        summary=summary,
        metadata=metadata or {}
    )