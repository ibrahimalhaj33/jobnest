from django.conf import settings
from django.db import models


class Course(models.Model):
    """A training course a seeker can browse and register for."""

    class Source(models.TextChoices):
        JOBNEST = 'JOBNEST', 'JobNest partner'
        EXTERNAL = 'EXTERNAL', 'External platform'

    title = models.CharField(max_length=150)
    provider = models.CharField(max_length=150)
    location = models.CharField(max_length=120)
    # Free text such as "4 Weeks", matching how the duration is displayed.
    duration = models.CharField(max_length=60)
    start_date = models.DateField()
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    # Courses hosted elsewhere (Coursera, Udemy) are listed with a link out
    # rather than an in-platform registration, since neither publishes a free
    # catalogue API to import from.
    source = models.CharField(
        max_length=10, choices=Source.choices, default=Source.JOBNEST
    )
    external_url = models.URLField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['start_date']

    def __str__(self):
        return f'{self.title} ({self.provider})'

    @property
    def is_external(self):
        return self.source == self.Source.EXTERNAL


class CourseRegistration(models.Model):
    """
    A seeker's registration for a course.

    The registration form asks for a name and email of its own, so those are
    stored per registration rather than read from the account.
    """

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Confirmation pending'
        CONFIRMED = 'CONFIRMED', 'Confirmed'

    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name='registrations'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='course_registrations',
    )
    full_name = models.CharField(max_length=120)
    email = models.EmailField()
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['course', 'user'], name='unique_registration_per_course'
            )
        ]

    def __str__(self):
        return f'{self.full_name} -> {self.course.title}'


class Assessment(models.Model):
    """
    A short multiple-choice test a seeker can take to gauge one skill.

    Assessments live alongside courses because a weak result points the seeker
    at the courses that cover the same skill area.
    """

    title = models.CharField(max_length=150)
    # Matched against course titles when suggesting what to study next.
    skill_area = models.CharField(max_length=80)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['title']

    def __str__(self):
        return self.title

    @property
    def question_count(self):
        return self.questions.count()


class Question(models.Model):
    assessment = models.ForeignKey(
        Assessment, on_delete=models.CASCADE, related_name='questions'
    )
    text = models.TextField()
    order = models.PositiveIntegerField(default=0)
    # Shown after grading, so a wrong answer teaches something.
    explanation = models.TextField(blank=True)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return self.text[:60]


class Choice(models.Model):
    question = models.ForeignKey(
        Question, on_delete=models.CASCADE, related_name='choices'
    )
    text = models.CharField(max_length=200)
    is_correct = models.BooleanField(default=False)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.text


class AssessmentAttempt(models.Model):
    """One completed run of an assessment, kept so progress is visible."""

    assessment = models.ForeignKey(
        Assessment, on_delete=models.CASCADE, related_name='attempts'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='assessment_attempts',
    )
    score = models.PositiveIntegerField(help_text='Percentage of correct answers.')
    correct_count = models.PositiveIntegerField()
    total_questions = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['user', '-created_at'])]

    def __str__(self):
        return f'{self.user.full_name} scored {self.score}% on {self.assessment.title}'

    @property
    def passed(self):
        return self.score >= 70
