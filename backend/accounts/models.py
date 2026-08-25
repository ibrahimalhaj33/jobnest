from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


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
