from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password

from .models import User

class UserRegistrationSerializer(serializers.ModelSerializer):

    password = serializers.CharField(
        write_only=True,
        validators=[validate_password]
    )

    class Meta:
        model = User

        fields = [
            "id",
            "email",
            "password",
            "first_name",
            "last_name"
        ]

        read_only_fields = ["id"]

    def create(self, validated_data):
        user = User.objects.create_user(
            email=validated_data["email"],
            password=validated_data["password"],
            first_name=validated_data.get("first_name", ""),
            last_name=validated_data.get("last_name", "")
        )

        return user


# We are using Serializer instead of ModelSerializer because our login request doesn't create or update a database model. It simply accepts credentials and validates their format. Therefore, a regular Serializer is sufficient.

class UserLoginSerializer(serializers.Serializer):  
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)