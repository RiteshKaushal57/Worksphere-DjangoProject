from rest_framework import serializers
from .models import Comment, Attachment, ActivityLog


class CommentSerializer(serializers.ModelSerializer):
    author = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Comment
        fields = [
            "id",
            "author",
            "body",
            "is_edited",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "author",
            "is_edited",
            "created_at",
            "updated_at",
        ]

class AttachmentSerializer(serializers.ModelSerializer):

    uploaded_by = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Attachment
        fields = [
            "id",
            "file",
            "original_filename",
            "content_type",
            "size_bytes",
            "uploaded_by",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "original_filename",
            "content_type",
            "size_bytes",
            "uploaded_by",
            "created_at",
        ]

class ActivityLogSerializer(serializers.ModelSerializer):

    actor = serializers.StringRelatedField(read_only=True)
    action = serializers.CharField(source="get_action_display", read_only=True)

    class Meta:
        model = ActivityLog
        fields = [
            "id",
            "actor",
            "action",
            "summary",
            "metadata",
            "created_at",
        ]

