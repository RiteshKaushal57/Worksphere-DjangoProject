from django.db import models
from django.conf import settings

class Organization(models.Model):

    name = models.CharField(max_length=50)
    description = models.TextField(blank=True)

    created_by = models.ForeignKey(

        # References the custom User model configured in settings.py.
        settings.AUTH_USER_MODEL,

        # Prevents deleting a user if an organization still references
        # that user as its creator.
        on_delete=models.PROTECT,

        # Defines the reverse relationship.
        # We can use user.created_organizations.all() to retrieve
        # organizations created by a particular user.
        related_name="created_organizations"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name



class OrganizationMembership(models.Model):

    class Role(models.TextChoices):
        OWNER = "OWNER", "Owner"
        ADMIN = "ADMIN", "Admin"
        MEMBER = "MEMBER", "Member"

    # Creates a ForeignKey relationship with the custom User model. One user can have multiple organization membership records.
    user = models.ForeignKey(

        # References our custom User model.
        settings.AUTH_USER_MODEL,

        # If a user is deleted, their associated membership records will also be deleted.
        on_delete=models.CASCADE,

        # Allows us to retrieve all organization memberships of a user using user.organization_memberships.all().
        related_name="organization_memberships"
    )

    # Creates a ForeignKey relationship with the Organization model.
    # One organization can have multiple membership records.
    organization = models.ForeignKey(

        # References the Organization model defined above.
        Organization,

        # If an organization is deleted, its associated membership records will also be deleted.
        on_delete=models.CASCADE,

        # Allows us to retrieve all members of an organization using
        # organization.memberships.all().
        related_name="memberships",
    )

    # Stores the role assigned to the user within the organization.
    role = models.CharField(

        # Allows a maximum of 10 characters, enough for OWNER, ADMIN and MEMBER.
        max_length=10,

        # Restricts the field to the predefined values in Role.
        choices=Role.choices,

        # Assigns MEMBER automatically if no other role is specified.
        default=Role.MEMBER
    )

    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:

        # Defines database-level constraints for this model.
        constraints = [

            # Ensures that the same user cannot have duplicate memberships in the same organization.
            models.UniqueConstraint(

                # The combination of user and organization must be unique.
                fields=["user", "organization"],

                # Gives this database constraint a descriptive name.
                name="unique_organization_membership"
            )
        ]


    def __str__(self):
        return f"{self.user.email} - {self.organization.name}"



