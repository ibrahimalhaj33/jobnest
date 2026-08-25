from django.conf import settings
from django.db import models


class Notification(models.Model):
    """
    An in-app alert shown under the bell icon.

    Records are created by the server whenever something happens that the
    recipient should know about: an employer deciding on an application, or an
    administrator approving or rejecting a job posting.
    """

    class Kind(models.TextChoices):
        APPLICATION_UPDATE = 'APPLICATION_UPDATE', 'Application update'
        NEW_APPLICANT = 'NEW_APPLICANT', 'New applicant'
        JOB_REVIEWED = 'JOB_REVIEWED', 'Job reviewed'
        NEW_JOB = 'NEW_JOB', 'New job posted'
        MESSAGE = 'MESSAGE', 'New message'
        INTERVIEW = 'INTERVIEW', 'Interview'
        SUPPORT = 'SUPPORT', 'Support'
        SYSTEM = 'SYSTEM', 'System'

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
    )
    kind = models.CharField(
        max_length=20, choices=Kind.choices, default=Kind.SYSTEM
    )
    title = models.CharField(max_length=150)
    message = models.TextField(blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            # The unread badge queries by recipient and read flag on every load.
            models.Index(fields=['recipient', 'is_read']),
        ]

    def __str__(self):
        return f'{self.title} -> {self.recipient.full_name}'


def notify(recipient, title, message='', kind=Notification.Kind.SYSTEM):
    """Small helper so other apps do not need to import the model directly."""
    return Notification.objects.create(
        recipient=recipient, title=title, message=message, kind=kind
    )
