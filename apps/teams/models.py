from django.db import models
from django.conf import settings
from apps.organizations.models import Organization


class Team(models.Model):
    name = models.CharField(max_length=100)

    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="teams"
    )

    description = models.TextField(blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_teams"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "name"],
                name="unique_team_name_per_organization"
            )
        ]

    def __str__(self):
        return f"{self.name} - {self.organization.name}"



class TeamMembership(models.Model):

    class Role(models.TextChoices):
        TEAM_LEAD = "TEAM_LEAD", "Team Lead"
        MEMBER = "MEMBER", "Member"

    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name="memberships"
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="team_memberships"
    )

    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.MEMBER
    )

    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["team", "user"],
                name="unique_team_membership"
            )
        ]

    def __str__(self):
        return f"{self.user.email} - {self.team.name} ({self.role})"