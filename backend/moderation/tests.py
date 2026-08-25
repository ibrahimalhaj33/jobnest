from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import EmployerProfile, User
from jobs.models import Job
from notifications.models import Notification

from .models import Report


def make_user(email, role, full_name='Test User'):
    return User.objects.create_user(
        email=email, password='strong-pass-123', full_name=full_name, role=role
    )


class ReportTests(APITestCase):
    """FR40 — reporting suspicious content."""

    def setUp(self):
        self.seeker = make_user('seeker@example.com', User.Role.SEEKER, 'Maryam')
        self.other = make_user('other@example.com', User.Role.SEEKER, 'Layan')
        self.employer = make_user('employer@example.com', User.Role.EMPLOYER, 'Sami')
        EmployerProfile.objects.create(user=self.employer, company_name='CodeLabs')
        self.admin = make_user('admin@example.com', User.Role.ADMIN, 'Admin')

        self.job = Job.objects.create(
            employer=self.employer,
            title='Too good to be true',
            description='Send us a fee first.',
            location='Remote',
            status=Job.Status.APPROVED,
        )
        self.payload = {
            'kind': 'JOB',
            'target_id': self.job.id,
            'reason': 'SCAM',
            'details': 'They asked me to pay a deposit.',
        }

    def test_reporting_a_job_notifies_administrators(self):
        self.client.force_authenticate(self.seeker)
        response = self.client.post(reverse('report-list'), self.payload)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], 'OPEN')
        # The label is captured so the report reads well later.
        self.assertIn('Too good to be true', response.data['target_label'])
        self.assertEqual(
            self.admin.notifications.filter(kind=Notification.Kind.SUPPORT).count(), 1
        )

    def test_the_same_item_cannot_be_reported_twice_by_one_person(self):
        self.client.force_authenticate(self.seeker)
        self.client.post(reverse('report-list'), self.payload)
        response = self.client.post(reverse('report-list'), self.payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_two_people_may_report_the_same_item(self):
        self.client.force_authenticate(self.seeker)
        self.client.post(reverse('report-list'), self.payload)
        self.client.force_authenticate(self.other)
        response = self.client.post(reverse('report-list'), self.payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Report.objects.count(), 2)

    def test_a_user_sees_only_their_own_reports(self):
        self.client.force_authenticate(self.seeker)
        self.client.post(reverse('report-list'), self.payload)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(reverse('report-list')).data['count'], 0)

    def test_an_administrator_sees_every_report(self):
        self.client.force_authenticate(self.seeker)
        self.client.post(reverse('report-list'), self.payload)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get(reverse('report-list')).data['count'], 1)

    def test_actioning_a_report_can_take_the_posting_down(self):
        self.client.force_authenticate(self.seeker)
        report_id = self.client.post(reverse('report-list'), self.payload).data['id']

        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse('report-review', args=[report_id]),
            {
                'status': 'ACTIONED',
                'admin_note': 'Confirmed as a scam.',
                'unpublish_job': True,
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, Job.Status.REJECTED)
        # Both the employer and the reporter are told.
        self.assertTrue(self.employer.notifications.exists())
        self.assertTrue(
            self.seeker.notifications.filter(title__contains='was reviewed').exists()
        )

    def test_dismissing_a_report_leaves_the_posting_alone(self):
        self.client.force_authenticate(self.seeker)
        report_id = self.client.post(reverse('report-list'), self.payload).data['id']

        self.client.force_authenticate(self.admin)
        self.client.post(
            reverse('report-review', args=[report_id]),
            {'status': 'DISMISSED', 'admin_note': 'Looks legitimate.'},
        )

        self.job.refresh_from_db()
        self.assertEqual(self.job.status, Job.Status.APPROVED)
        self.assertEqual(Report.objects.get(pk=report_id).status, 'DISMISSED')

    def test_an_ordinary_user_cannot_review_reports(self):
        self.client.force_authenticate(self.seeker)
        report_id = self.client.post(reverse('report-list'), self.payload).data['id']
        response = self.client.post(
            reverse('report-review', args=[report_id]),
            {'status': 'DISMISSED', 'admin_note': 'nothing to see'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_reporting_requires_authentication(self):
        self.assertEqual(
            self.client.post(reverse('report-list'), self.payload).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
