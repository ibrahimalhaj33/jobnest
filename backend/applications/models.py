from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from jobs.models import Job


class Application(models.Model):
    """
    A seeker's application to one job.

    The status drives the three-step progress trail on the seeker's
    "My Applications" screen, and the employer's decision message is stored so
    the applicant can read the reply they were sent.
    """

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        REVIEWED = 'REVIEWED', 'Under review'
        ACCEPTED = 'ACCEPTED', 'Accepted'
        REJECTED = 'REJECTED', 'Rejected'
        WITHDRAWN = 'WITHDRAWN', 'Withdrawn by applicant'

    job = models.ForeignKey(
        Job, on_delete=models.CASCADE, related_name='applications'
    )
    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='applications',
    )
    cv_file = models.FileField(upload_to='cvs/', blank=True)
    cover_letter = models.TextField(blank=True)

    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
    )
    decision_message = models.TextField(blank=True)
    decided_at = models.DateTimeField(null=True, blank=True)
    withdrawn_at = models.DateTimeField(null=True, blank=True)

    # The employer's private rating of the candidate, 1-5.
    employer_rating = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    employer_notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            # A seeker may only apply to a given job once.
            models.UniqueConstraint(
                fields=['job', 'applicant'], name='unique_application_per_job'
            )
        ]
        indexes = [
            models.Index(fields=['applicant', '-created_at']),
            models.Index(fields=['job', 'status']),
        ]

    def __str__(self):
        return f'{self.applicant.full_name} -> {self.job.title}'

    @property
    def is_decided(self):
        return self.status in {self.Status.ACCEPTED, self.Status.REJECTED}

    @property
    def is_withdrawn(self):
        return self.status == self.Status.WITHDRAWN

    @property
    def can_be_withdrawn(self):
        """Only before the employer has decided, and only once."""
        return not self.is_decided and not self.is_withdrawn


class InterviewFeedback(models.Model):
    """
    A seeker's rating of the interview experience for one application.

    Kept separate from the application so the employer's decision and the
    candidate's opinion of the process stay independent records.
    """

    application = models.OneToOneField(
        Application, on_delete=models.CASCADE, related_name='interview_feedback'
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField(blank=True)
    would_recommend = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.rating}/5 for {self.application.job.title}'
