from rest_framework import serializers

from .models import Conversation, Interview, Message, SupportTicket


class MessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.full_name', read_only=True)
    is_mine = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = ['id', 'sender', 'sender_name', 'is_mine', 'body', 'is_read', 'created_at']
        read_only_fields = ['sender', 'is_read', 'created_at']

    def get_is_mine(self, obj):
        request = self.context.get('request')
        return bool(request and obj.sender_id == request.user.id)


class ConversationSerializer(serializers.ModelSerializer):
    """A thread summarised for the inbox list."""

    other_name = serializers.SerializerMethodField()
    other_id = serializers.SerializerMethodField()
    job_title = serializers.CharField(source='job.title', read_only=True, default=None)
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = [
            'id',
            'other_id',
            'other_name',
            'job',
            'job_title',
            'last_message',
            'unread_count',
            'updated_at',
        ]

    def _viewer(self):
        request = self.context.get('request')
        return request.user if request else None

    def get_other_name(self, obj):
        viewer = self._viewer()
        return obj.other_participant(viewer).full_name if viewer else ''

    def get_other_id(self, obj):
        viewer = self._viewer()
        return obj.other_participant(viewer).id if viewer else None

    def get_last_message(self, obj):
        message = obj.messages.order_by('-created_at').first()
        return message.body[:80] if message else ''

    def get_unread_count(self, obj):
        viewer = self._viewer()
        if viewer is None:
            return 0
        return obj.messages.filter(is_read=False).exclude(sender=viewer).count()


class StartConversationSerializer(serializers.Serializer):
    """Open (or reuse) a thread with another user and send the first message."""

    recipient_id = serializers.IntegerField()
    job_id = serializers.IntegerField(required=False, allow_null=True)
    body = serializers.CharField()


class InterviewSerializer(serializers.ModelSerializer):
    candidate_name = serializers.CharField(
        source='application.applicant.full_name', read_only=True
    )
    job_title = serializers.CharField(source='application.job.title', read_only=True)
    company = serializers.CharField(source='application.job.company', read_only=True)

    class Meta:
        model = Interview
        fields = [
            'id',
            'application',
            'candidate_name',
            'job_title',
            'company',
            'scheduled_for',
            'duration_minutes',
            'meeting_url',
            'notes',
            'status',
            'created_at',
        ]
        read_only_fields = ['meeting_url', 'created_at']


class ScheduleInterviewSerializer(serializers.Serializer):
    application_id = serializers.IntegerField()
    scheduled_for = serializers.DateTimeField()
    duration_minutes = serializers.IntegerField(default=30, min_value=10, max_value=240)
    notes = serializers.CharField(required=False, allow_blank=True)


class SupportTicketSerializer(serializers.ModelSerializer):
    """
    A support request.

    The sender's name and email are exposed so an administrator reviewing the
    queue knows who wrote it; the person who raised it only ever sees their own
    tickets, so this reveals nothing to other users.
    """

    from_name = serializers.CharField(source='user.full_name', read_only=True)
    from_email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = SupportTicket
        fields = [
            'id',
            'from_name',
            'from_email',
            'subject',
            'category',
            'message',
            'status',
            'admin_reply',
            'created_at',
        ]
        read_only_fields = ['status', 'admin_reply', 'created_at']


class SupportReplySerializer(serializers.Serializer):
    """An administrator's answer to a support request."""

    admin_reply = serializers.CharField()
    resolve = serializers.BooleanField(default=True)
