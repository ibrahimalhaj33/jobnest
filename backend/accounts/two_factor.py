"""
Two-factor authentication.

When a user turns this on, signing in takes two steps: the password as usual,
then a six-digit code emailed to the address on the account. The code is
hashed at rest, expires after ten minutes, works once, and is discarded after
five wrong guesses.

Delivery is by email only. Sending codes by SMS needs a paid gateway account
with a registered sender ID, which this project does not have, so the SMS half
of the requirement is not implemented.
"""

from django.conf import settings
from django.core.mail import send_mail

from .models import TwoFactorCode

MESSAGES = {
    TwoFactorCode.Purpose.LOGIN: (
        'Your JobNest sign-in code',
        'Use the code below to finish signing in. It expires in ten minutes.\n\n'
        '    {code}\n\n'
        'If you did not try to sign in, change your password.\n',
    ),
    TwoFactorCode.Purpose.ENABLE: (
        'Confirm two-factor authentication',
        'Use the code below to turn on two-factor authentication.\n\n'
        '    {code}\n\n'
        'After this, signing in will need a code as well as your password.\n',
    ),
}


def send_code(user, purpose):
    """Issue a code, email it, and return the challenge to hand to the client."""
    record, code = TwoFactorCode.issue(user, purpose)
    subject, body = MESSAGES[purpose]

    send_mail(
        subject=subject,
        message=f'Hello {user.full_name},\n\n' + body.format(code=code),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=True,
    )
    return record


def consume(challenge, code, purpose):
    """
    Check a submitted code against a challenge.

    Returns (user, None) when it is correct, or (None, reason) when it is not.
    The reasons are deliberately plain so the interface can explain what to do
    without revealing whether the challenge exists.
    """
    record = TwoFactorCode.objects.filter(
        challenge=challenge, purpose=purpose
    ).select_related('user').first()

    if record is None:
        return None, 'This code request is no longer valid. Please start again.'
    if record.used_at is not None:
        return None, 'That code has already been used.'
    if record.is_expired:
        return None, 'That code has expired. Please request a new one.'
    if record.attempts >= TwoFactorCode.MAX_ATTEMPTS:
        return None, 'Too many incorrect attempts. Please request a new code.'

    if not record.verify(code):
        remaining = TwoFactorCode.MAX_ATTEMPTS - record.attempts
        if remaining <= 0:
            return None, 'Too many incorrect attempts. Please request a new code.'
        return None, f'That code is not correct. {remaining} attempt(s) left.'

    return record.user, None
