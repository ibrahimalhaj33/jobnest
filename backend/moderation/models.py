"""
Content moderation.

Users can flag a job posting, an employer or a message they believe is
suspicious. Reports go to the administrators, who decide what to do and record
the outcome.
"""

from django.conf import settings
from django.db import models


class Report(models.Model):
    """
    Something a user has flagged for an administrator to look at.

    The target is stored as a kind plus an id rather than a foreign key,
    because a report can point at three different models and must survive the
    thing it reports being deleted.
    """

    class Kind(models.TextChoices):
        JOB = 'JOB', 'Job posting'
        EMPLOYER = 'EMPLOYER', 'Employer'
        MESSAGE = 'MESSAGE', 'Message'

    class Reason(models.TextChoices):
        SPAM = 'SPAM', 'Spam or advertising'
        FAKE = 'FAKE', 'Fake or misleading'
        SCAM = 'SCAM', 'Asks for money or personal data'
        OFFENSIVE = 'OFFENSIVE', 'Offensive or inappropriate'
        OTHER = 'OTHER', 'Something else'

    class Status(models.TextChoices):
        OPEN = 'OPEN', 'Awaiting review'
        ACTIONED = 'ACTIONED', 'Action taken'
        DISMISSED = 'DISMISSED', 'No action needed'

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reports_made',
    )
    kind = models.CharField(max_length=10, choices=Kind.choices)
    target_id = models.PositiveIntegerField()
    # Kept as text so the report still reads sensibly if the target is removed.
    target_label = models.CharField(max_length=200, blank=True)

    reason = models.CharField(
        max_length=10, choices=Reason.choices, default=Reason.OTHER
    )
    details = models.TextField(blank=True)

    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.OPEN
    )
    admin_note = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reports_reviewed',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            # One report per person per item, so a single user cannot inflate
            # the queue by flagging the same posting repeatedly.
            models.UniqueConstraint(
                fields=['reporter', 'kind', 'target_id'],
                name='unique_report_per_target',
            )
        ]
        indexes = [models.Index(fields=['status', '-created_at'])]

    def __str__(self):
        return f'{self.get_kind_display()} #{self.target_id} ({self.get_status_display()})'
