from rest_framework import serializers
from django.contrib.auth import get_user_model

from .models import Team, TeamMembership
from apps.organizations.models import OrganizationMembership



class TeamSerializer(serializers.ModelSerializer):

    class Meta:
        model = Team

        fields = [
            "id",
            "name",
            "organization",
            "description",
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



class AddTeamMemberSerializer(serializers.Serializer):

    email = serializers.EmailField(write_only=True)

    role = serializers.ChoiceField(
        choices=TeamMembership.Role.choices
    )

    id = serializers.IntegerField(read_only=True)

    user_email = serializers.EmailField(
        source="user.email",
        read_only=True
    )

    joined_at = serializers.DateTimeField(read_only=True)

    def validate_email(self, value):

        User = get_user_model()

        try:
            user = User.objects.get(email__iexact=value)

        except User.DoesNotExist:
            raise serializers.ValidationError(
                "No user with this email found."
            )

        team = self.context["team"]
        organization = team.organization

        if not OrganizationMembership.objects.filter(
            organization=organization,
            user=user
        ).exists():
            raise serializers.ValidationError(
                "The user does not belong to the organization."
            )

        if TeamMembership.objects.filter(
            team=team,
            user=user
        ).exists():
            raise serializers.ValidationError(
                "The user is already a team member."
            )

        return user

    def create(self, validated_data):

        team = self.context["team"]

        user = validated_data.pop("email")

        return TeamMembership.objects.create(
            team=team,
            user=user,
            **validated_data
        )




class ListTeamMemberSerializer(serializers.ModelSerializer):

    user_email = serializers.EmailField(
        source="user.email",
        read_only=True
    )

    first_name = serializers.CharField(
        source="user.first_name",
        read_only=True
    )

    last_name = serializers.CharField(
        source="user.last_name",
        read_only=True
    )

    class Meta:
        model = TeamMembership

        fields = [
            "id",
            "user_email",
            "first_name",
            "last_name",
            "role",
            "joined_at"
        ]

        read_only_fields = fields




class UpdateTeamMemberSerializer(serializers.ModelSerializer):

    role = serializers.ChoiceField(
        choices=TeamMembership.Role.choices
    )

    class Meta:
        model = TeamMembership

        fields = [
            "id",
            "user",
            "team",
            "role",
            "joined_at"
        ]

        read_only_fields = [
            "id",
            "user",
            "team",
            "joined_at"
        ]