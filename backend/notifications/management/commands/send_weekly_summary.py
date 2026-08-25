"""
Email the weekly summary to seekers who asked for one.

Run with:  python manage.py send_weekly_summary

Intended to be triggered by a scheduled task once a week. In development the
console email backend prints each message to the terminal.
"""

from django.core.management.base import BaseCommand

from notifications.services import send_weekly_summary


class Command(BaseCommand):
    help = 'Send the weekly activity summary email to subscribed job seekers.'

    def handle(self, *args, **options):
        sent = send_weekly_summary()
        self.stdout.write(self.style.SUCCESS(f'Weekly summary sent to {sent} seeker(s).'))
