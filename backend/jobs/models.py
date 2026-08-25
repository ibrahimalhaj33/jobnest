from django.conf import settings
from django.db import models


class Job(models.Model):
    """
    A job posting created by an employer.

    A new posting starts as PENDING and is only visible to seekers once an
    administrator approves it, which is the moderation step the "Supervisor
    Review" screen performs.
    """

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending review'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'

    class SalaryPeriod(models.TextChoices):
        MONTH = 'month', 'Per month'
        YEAR = 'year', 'Per year'
        HOUR = 'hour', 'Per hour'

    employer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='jobs',
    )
    title = models.CharField(max_length=150)
    description = models.TextField()
    location = models.CharField(max_length=120)

    # The interface shows a single salary string such as "600-700 JOD/month".
    # Storing the bounds separately keeps the value searchable and sortable;
    # the serializer rebuilds the original string for display.
    salary_min = models.PositiveIntegerField(null=True, blank=True)
    salary_max = models.PositiveIntegerField(null=True, blank=True)
    currency = models.CharField(max_length=8, default='JOD')
    salary_period = models.CharField(
        max_length=10, choices=SalaryPeriod.choices, default=SalaryPeriod.MONTH
    )

    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,  # removing a moderator must not delete jobs
        null=True,
        blank=True,
        related_name='reviewed_jobs',
    )
    review_note = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            # Every seeker-facing listing filters on status and orders by date.
            models.Index(fields=['status', '-created_at']),
        ]

    def __str__(self):
        return f'{self.title} ({self.company})'

    @property
    def company(self):
        """The posting employer's company name, or their own name as a fallback."""
        profile = getattr(self.employer, 'employer_profile', None)
        return profile.company_name if profile else self.employer.full_name

    @property
    def salary_display(self):
        """Rebuild the salary string the interface expects, e.g. "600-700 JOD/month"."""
        if self.salary_min and self.salary_max and self.salary_min != self.salary_max:
            amount = f'{self.salary_min}-{self.salary_max}'
        elif self.salary_min or self.salary_max:
            amount = str(self.salary_min or self.salary_max)
        else:
            return 'Not specified'
        return f'{amount} {self.currency}/{self.salary_period}'


class SavedJob(models.Model):
    """A job a seeker bookmarked to revisit later."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='saved_jobs',
    )
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='saved_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'job'], name='unique_saved_job_per_user'
            )
        ]

    def __str__(self):
        return f'{self.user.full_name} saved {self.job.title}'
