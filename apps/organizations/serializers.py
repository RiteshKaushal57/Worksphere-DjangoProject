from rest_framework import serializers
from .models import Organization, OrganizationMembership
from django.contrib.auth import get_user_model



class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization # Tells DRF that serializer will work with Organization model

        fields = [    # Tells DRF which fields should be included in the API representation.
            "id",
            "name",
            "description",
            'created_by',
            'created_at',
            'updated_at'
        ]

        read_only_fields = [  # These fields wont be provided by the client. These will be handeled by the backend itself.
            "id",
            'created_by',
            'created_at',
            'updated_at'
        ]


class AddOrganizationMemberSerializer(serializers.Serializer):

    email = serializers.EmailField(write_only=True) # Checks whether the submitted value has a valid email format. It means the field is accepted as input but isn't included in the response.

    user_email = serializers.EmailField(
        source="user.email",
        read_only=True
    )

    role = serializers.ChoiceField(
        choices=[
            OrganizationMembership.Role.ADMIN,
            OrganizationMembership.Role.MEMBER
        ]
    )

    def validate_email(self, value):
        User = get_user_model()

        try:
            user = User.objects.get(email__iexact=value)
        except User.DoesNotExist:
            raise serializers.ValidationError(
                "No user exists with this email address."
            )

        organization = self.context["organization"]

        if OrganizationMembership.objects.filter(
            user=user,
            organization=organization
        ).exists():
            raise serializers.ValidationError(
                "This user is already a member of this organization."
            )

        return value

    def create(self, validated_data):
        email = validated_data.pop("email")
        organization = validated_data.pop("organization")

        User = get_user_model()
        user = User.objects.get(email__iexact=email)

        return OrganizationMembership.objects.create(
            user=user,
            organization=organization,
            **validated_data
        )


class OrganizationMembershipListSerializer(serializers.ModelSerializer):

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
        model = OrganizationMembership

        fields = [
            "id",
            "user_email",
            "first_name",
            "last_name",
            "role",
            "joined_at"
        ]


class UpdateOrganizationMemberSerializer(serializers.ModelSerializer):

    role = serializers.ChoiceField(
        choices=[
            OrganizationMembership.Role.ADMIN,
            OrganizationMembership.Role.MEMBER
        ]
    )

    class Meta:
        model = OrganizationMembership
        fields = ["id", "role", "joined_at"]
        read_only_fields = ["id", "joined_at"]