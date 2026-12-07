from rest_framework import serializers

from .models import Project, ProjectMembership
from apps.organizations.models import OrganizationMembership


class ProjectSerializer(serializers.ModelSerializer):

    def validate_project_key(self, value):

        organization = self.context["organization"]

        value = value.strip().upper()

        projects = Project.objects.filter(
            organization=organization,
            project_key=value
        )

        if self.instance:
            projects = projects.exclude(pk=self.instance.pk)

        if projects.exists():
            raise serializers.ValidationError(
                "This project key is already used in this organization."
            )

        return value

    def validate_team(self, value):

        if value and value.organization_id != self.context["organization"].id:
            raise serializers.ValidationError(
                "The selected team does not belong to this organization."
            )

        return value

    def validate(self, attrs):

        start_date = attrs.get(
            "start_date",
            getattr(self.instance, "start_date", None)
        )

        target_end_date = attrs.get(
            "target_end_date",
            getattr(self.instance, "target_end_date", None)
        )

        if start_date and target_end_date:
            if start_date > target_end_date:
                raise serializers.ValidationError({
                    "target_end_date": "Target end date cannot be earlier than start date."
                })

        return attrs

    class Meta:

        model = Project

        fields = [
            "id",
            "organization",
            "team",
            "name",
            "project_key",
            "description",
            "status",
            "start_date",
            "target_end_date",
            "created_by",
            "created_at",
            "updated_at"
        ]

        read_only_fields = [
            "id",
            "organization",
            "created_by",
            "created_at",
            "updated_at"
        ]


class ProjectListSerializer(serializers.ModelSerializer):

    class Meta:
    
            model = Project
    
            fields = [
                "id",
                "team",
                "name",
                "project_key",
                "description",
                "status",
                "start_date",
                "target_end_date",
            ]
    
            read_only_fields = fields


class ProjectDetailSerializer(serializers.ModelSerializer):

    class Meta:
        model = Project

        fields = [
            "id",
            "organization",
            "team",
            "name",
            "project_key",
            "description",
            "status",
            "start_date",
            "target_end_date",
            "created_by",
            "created_at",
            "updated_at"
        ]

        read_only_fields = fields


class ProjectUpdateSerializer(serializers.ModelSerializer):

    def validate_project_key(self, value):

        projects = Project.objects.filter(
            organization=self.instance.organization,
            project_key=value
        ).exclude(
            pk=self.instance.pk
        )

        if projects.exists():
            raise serializers.ValidationError(
                "This project key is already used in this organization."
            )

        return value

    def validate_team(self, value):

        if value and value.organization_id != self.instance.organization_id:
            raise serializers.ValidationError(
                "The selected team does not belong to this organization."
            )

        return value

    def validate(self, attrs):

        start_date = attrs.get(
            "start_date",
            self.instance.start_date
        )

        target_end_date = attrs.get(
            "target_end_date",
            self.instance.target_end_date
        )

        if start_date and target_end_date:
            if start_date > target_end_date:
                raise serializers.ValidationError({
                    "target_end_date": "Target end date cannot be earlier than start date."
                })

        return attrs

    class Meta:

        model = Project

        fields = [
            "id",
            "organization",
            "team",
            "name",
            "project_key",
            "description",
            "status",
            "start_date",
            "target_end_date",
            "created_by",
            "created_at",
            "updated_at"
        ]

        read_only_fields = [
            "id",
            "organization",
            "created_by",
            "created_at",
            "updated_at"
        ]


class ProjectMembershipSerializer(serializers.ModelSerializer):

    def validate_user(self, value):

        project = self.context["project"]

        is_org_member = OrganizationMembership.objects.filter(
            organization=project.organization,
            user=value
        ).exists()

        if not is_org_member:
            raise serializers.ValidationError("This user is not a member of the organization")

        already_member = ProjectMembership.objects.filter(
            organization=project,
            user=value
        ).exists()

        if already_member:
            raise serializers.ValidationError("The user is already the member of the project")

        return value

    class Meta:
        model = ProjectMembership
        fields = [
            "id",
            "user",
            "role",
            "added_by",
            "joined_at"
        ]
        read_only_fields = ["id", "added_by", "joined_at"]

class ProjectMembershipUpdateSerializer(serializers.ModelSerializer):

    class Meta:
        model = ProjectMembership
        fields = [
            "id",
            "user",
            "role",
            "added_by",
            "joined_at"
        ]
        read_only_fields = [
            "id",
            "user",
            "added_by",
            "joined_at"
        ]






