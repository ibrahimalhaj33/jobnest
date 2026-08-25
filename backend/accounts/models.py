import datetime
import secrets
import uuid

from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    """Manager for a user model that identifies people by email, not username."""

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError('An email address is required.')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', User.Role.ADMIN)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('A superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('A superuser must have is_superuser=True.')

        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    """
    The single account model for the platform.

    The sign-up form collects one "Full name" field and an email address, so
    `username` and the first/last name split inherited from Django are dropped
    in favour of `email` as the login identifier and a single `full_name`.
    """

    class Role(models.TextChoices):
        SEEKER = 'SEEKER', 'Job Seeker'
        EMPLOYER = 'EMPLOYER', 'Employer'
        ADMIN = 'ADMIN', 'Administrator'

    username = None
    first_name = None
    last_name = None

    email = models.EmailField('email address', unique=True)
    full_name = models.CharField(max_length=120)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.SEEKER)

    # When on, signing in needs a one-time code emailed to this address.
    two_factor_enabled = models.BooleanField(
        default=False, verbose_name='two-factor authentication'
    )

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name']

    objects = UserManager()

    class Meta:
        ordering = ['-date_joined']

    def __str__(self):
        return f'{self.full_name} <{self.email}>'

    @property
    def is_seeker(self):
        return self.role == self.Role.SEEKER

    @property
    def is_employer(self):
        return self.role == self.Role.EMPLOYER

    @property
    def is_admin_role(self):
        return self.role == self.Role.ADMIN


class TwoFactorCode(models.Model):
    """
    A one-time code sent by email.

    The code itself is hashed, exactly as a password is, so reading the
    database does not hand someone a working code. A code is single use, valid
    for ten minutes, and gives up after a handful of wrong guesses.
    """

    class Purpose(models.TextChoices):
        LOGIN = 'LOGIN', 'Sign in'
        ENABLE = 'ENABLE', 'Turn on two-factor authentication'

    LIFETIME = datetime.timedelta(minutes=10)
    MAX_ATTEMPTS = 5
    CODE_LENGTH = 6

    # Sent to the client instead of the code, so one cannot be guessed from
    # a predictable identifier.
    challenge = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(
        'accounts.User', on_delete=models.CASCADE, related_name='two_factor_codes'
    )
    purpose = models.CharField(
        max_length=10, choices=Purpose.choices, default=Purpose.LOGIN
    )
    code_hash = models.CharField(max_length=128)
    attempts = models.PositiveSmallIntegerField(default=0)
    used_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['challenge'])]

    def __str__(self):
        return f'{self.get_purpose_display()} code for {self.user.email}'

    @classmethod
    def issue(cls, user, purpose):
        """
        Create a fresh code, returning the record and the plain code to send.

        Any earlier unused code for the same purpose is discarded, so only the
        most recent email ever works.
        """
        cls.objects.filter(user=user, purpose=purpose, used_at__isnull=True).delete()

        code = ''.join(secrets.choice('0123456789') for _ in range(cls.CODE_LENGTH))
        record = cls.objects.create(
            user=user,
            purpose=purpose,
            code_hash=make_password(code),
            expires_at=timezone.now() + cls.LIFETIME,
        )
        return record, code

    @property
    def is_expired(self):
        return timezone.now() >= self.expires_at

    @property
    def is_usable(self):
        return (
            self.used_at is None
            and not self.is_expired
            and self.attempts < self.MAX_ATTEMPTS
        )

    def verify(self, code):
        """Check a submitted code, counting the attempt either way."""
        if not self.is_usable:
            return False

        if not check_password(code, self.code_hash):
            self.attempts += 1
            self.save(update_fields=['attempts'])
            return False

        self.used_at = timezone.now()
        self.save(update_fields=['used_at'])
        return True


class SeekerProfile(models.Model):
    """Extra details and alert preferences belonging to a job seeker."""

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='seeker_profile'
    )
    headline = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    location = models.CharField(max_length=120, blank=True)

    # External profiles. GitHub can be imported automatically; LinkedIn is
    # stored as a link because their API is not open to student projects.
    github_username = models.CharField(max_length=60, blank=True)
    linkedin_url = models.URLField(blank=True)

    # The three checkboxes on the seeker's settings screen.
    notify_new_job = models.BooleanField(default=False)
    notify_application_update = models.BooleanField(default=True)
    notify_weekly_summary = models.BooleanField(default=True)

    def __str__(self):
        return f'Seeker profile of {self.user.full_name}'


class EmployerProfile(models.Model):
    """
    Company details for an employer account.

    The company is stored here rather than as its own table because a job's
    company is always the posting employer's, and the interface has no company
    profile page that would need separate records.
    """

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='employer_profile'
    )
    company_name = models.CharField(max_length=150)
    company_location = models.CharField(max_length=120, blank=True)
    company_website = models.URLField(blank=True)
    about = models.TextField(blank=True)

    # Alert preferences, mirroring the ones a seeker has.
    notify_new_applicant = models.BooleanField(default=True)
    notify_job_reviewed = models.BooleanField(default=True)
    notify_weekly_summary = models.BooleanField(default=False)

    def __str__(self):
        return self.company_name


class Resume(models.Model):
    """
    The seeker's resume, as captured by the resume builder.

    `skills` is free text because the builder collects a single comma-separated
    line. It is also the input to the job match score.
    """

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='resume'
    )
    full_name = models.CharField(max_length=120, blank=True)
    job_title = models.CharField(max_length=150, blank=True)

    # Every section below is free text. One line becomes one bullet in the
    # exported PDF, and a section is left out entirely when it is empty.
    experience = models.TextField(blank=True)
    skills = models.TextField(blank=True)
    # Entries separated by a blank line; the first line of each is the title.
    education = models.TextField(blank=True)
    training = models.TextField(blank=True, help_text='Courses and certifications.')
    projects = models.TextField(blank=True)
    languages = models.TextField(blank=True)
    interests = models.TextField(blank=True, help_text='Hobbies and interests.')

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'Resume of {self.user.full_name}'

    def skill_list(self):
        """
        Split the free-text skills field into cleaned, lowercase entries.

        Commas inside brackets are ignored, so an entry such as
        "Programming fundamentals (Java, C++)" stays in one piece instead of
        being torn in half.
        """
        text = self.skills.replace('\n', ',')
        entries, current, depth = [], [], 0

        for char in text:
            if char in '([':
                depth += 1
            elif char in ')]':
                depth = max(0, depth - 1)

            if char == ',' and depth == 0:
                entries.append(''.join(current))
                current = []
            else:
                current.append(char)

        entries.append(''.join(current))
        return [entry.strip().lower() for entry in entries if entry.strip()]
