"""
Alerting seekers about new opportunities.

Two channels are used together: an in-app notification, which the bell picks up
the next time the interface polls, and an email for seekers who asked for one.

Email uses Django's console backend in development, so messages are printed to
the terminal rather than needing an SMTP server. SMS is not implemented: every
gateway that can deliver to Jordanian numbers requires a paid account, so the
requirement is met by email only.
"""

from django.conf import settings
from django.core.mail import send_mail

from accounts.models import Resume, SeekerProfile
from jobs.services import calculate_match_score

from .models import Notification

# Only alert people whose resume is a reasonable fit, so the feature is useful
# rather than noisy.
MATCH_THRESHOLD = 50


def _send_email(recipient, subject, body):
    """Send an email, ignoring delivery problems so alerts never break a request."""
    try:
        send_mail(
            subject=subject,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient.email],
            fail_silently=True,
        )
    except Exception:
        # An alert is never important enough to fail the action that caused it.
        pass


def alert_seekers_about_job(job):
    """
    Notify interested seekers that a job has just been published.

    Called when an administrator approves a posting, so the alert reaches
    seekers as soon as the job becomes visible rather than on a nightly batch.
    Returns how many people were alerted.
    """
    profiles = SeekerProfile.objects.filter(
        notify_new_job=True, user__is_active=True
    ).select_related('user')

    resumes = {
        resume.user_id: resume
        for resume in Resume.objects.filter(
            user__in=[profile.user_id for profile in profiles]
        )
    }

    alerted = 0
    for profile in profiles:
        score = calculate_match_score(job, resumes.get(profile.user_id))
        # Seekers without a resume still hear about new jobs.
        if score is not None and score < MATCH_THRESHOLD:
            continue

        Notification.objects.create(
            recipient=profile.user,
            kind=Notification.Kind.NEW_JOB,
            title=f'New job: {job.title} at {job.company}',
            message=f'{job.location} · {job.salary_display}',
        )
        _send_email(
            profile.user,
            subject=f'New job on JobNest: {job.title}',
            body=(
                f'Hello {profile.user.full_name},\n\n'
                f'{job.title} at {job.company} has just been published.\n'
                f'Location: {job.location}\n'
                f'Salary: {job.salary_display}\n\n'
                f'Open JobNest to apply.\n'
            ),
        )
        alerted += 1

    return alerted


def send_weekly_summary():
    """
    Email a short activity summary to seekers who asked for one.

    Run from the `send_weekly_summary` management command, which a scheduled
    task can call once a week.
    """
    from applications.models import Application
    from jobs.models import Job

    profiles = SeekerProfile.objects.filter(
        notify_weekly_summary=True, user__is_active=True
    ).select_related('user')

    open_jobs = Job.objects.filter(status=Job.Status.APPROVED).count()
    sent = 0

    for profile in profiles:
        applications = Application.objects.filter(applicant=profile.user)
        _send_email(
            profile.user,
            subject='Your weekly JobNest summary',
            body=(
                f'Hello {profile.user.full_name},\n\n'
                f'Open positions on JobNest: {open_jobs}\n'
                f'Your applications: {applications.count()} '
                f'({applications.filter(status=Application.Status.PENDING).count()} awaiting a decision)\n\n'
                f'Sign in to see what is new.\n'
            ),
        )
        sent += 1

    return sent
