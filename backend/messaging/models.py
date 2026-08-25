"""
Everything people write to each other, or to the platform.

Three concerns share this app because they are all message-shaped: direct
messages between a seeker and an employer, interview invitations attached to a
conversation, and support requests addressed to the administrators.
"""

from django.conf import settings
from django.db import models

from jobs.models import Job


class Conversation(models.Model):
    """
    A private thread between one seeker and one employer.

    A pair may only have a single thread, optionally anchored to the job that
    started it, so messages do not fragment across duplicates.
    """

    seeker = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='conversations_as_seeker',
    )
    employer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='conversations_as_employer',
    )
    job = models.ForeignKey(
        Job,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='conversations',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        constraints = [
            models.UniqueConstraint(
                fields=['seeker', 'employer'], name='unique_conversation_pair'
            )
        ]

    def __str__(self):
        return f'{self.seeker.full_name} and {self.employer.full_name}'

    def other_participant(self, user):
        return self.employer if user == self.seeker else self.seeker

    def includes(self, user):
        return user.id in {self.seeker_id, self.employer_id}


class Message(models.Model):
    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name='messages'
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_messages',
    )
    body = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
        indexes = [models.Index(fields=['conversation', 'created_at'])]

    def __str__(self):
        return f'{self.sender.full_name}: {self.body[:40]}'


class Interview(models.Model):
    """
    An interview an employer schedules with an applicant.

    The meeting link points at a Jitsi Meet room, which needs no account or API
    key on either side, so the invitation is genuinely joinable.
    """

    class Status(models.TextChoices):
        SCHEDULED = 'SCHEDULED', 'Scheduled'
        COMPLETED = 'COMPLETED', 'Completed'
        CANCELLED = 'CANCELLED', 'Cancelled'

    application = models.ForeignKey(
        'applications.Application',
        on_delete=models.CASCADE,
        related_name='interviews',
    )
    scheduled_for = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(default=30)
    meeting_url = models.URLField(blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.SCHEDULED
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['scheduled_for']

    def __str__(self):
        return f'Interview for {self.application} at {self.scheduled_for:%Y-%m-%d %H:%M}'


class SupportTicket(models.Model):
    """A question or problem a user sends to the administrators."""

    class Category(models.TextChoices):
        ACCOUNT = 'ACCOUNT', 'Account'
        JOBS = 'JOBS', 'Jobs and applications'
        TECHNICAL = 'TECHNICAL', 'Technical problem'
        OTHER = 'OTHER', 'Something else'

    class Status(models.TextChoices):
        OPEN = 'OPEN', 'Open'
        RESOLVED = 'RESOLVED', 'Resolved'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='support_tickets',
    )
    subject = models.CharField(max_length=150)
    category = models.CharField(
        max_length=10, choices=Category.choices, default=Category.OTHER
    )
    message = models.TextField()
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.OPEN
    )
    admin_reply = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['status', '-created_at'])]

    def __str__(self):
        return f'{self.subject} ({self.get_status_display()})'
