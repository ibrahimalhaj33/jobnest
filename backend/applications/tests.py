from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import EmployerProfile, User
from jobs.models import Job
from notifications.models import Notification

from .models import Application


def make_user(email, role, full_name='Test User'):
    return User.objects.create_user(
        email=email, password='strong-pass-123', full_name=full_name, role=role
    )


class ApplyToJobTests(APITestCase):
    def setUp(self):
        self.employer = make_user('employer@example.com', User.Role.EMPLOYER)
        EmployerProfile.objects.create(user=self.employer, company_name='CodeLabs')
        self.seeker = make_user('seeker@example.com', User.Role.SEEKER, 'Maryam Abaza')

        self.job = Job.objects.create(
            employer=self.employer,
            title='Frontend Developer',
            description='Build React interfaces.',
            location='Remote',
            status=Job.Status.APPROVED,
        )
        self.pending_job = Job.objects.create(
            employer=self.employer,
            title='Marketing Assistant',
            description='Run campaigns.',
            location='Amman, Jordan',
        )

    def test_seeker_can_apply_and_the_employer_is_notified(self):
        self.client.force_authenticate(self.seeker)
        response = self.client.post(reverse('job-apply', args=[self.job.id]))

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], Application.Status.PENDING)
        self.assertEqual(response.data['company'], 'CodeLabs')
        self.assertEqual(
            self.employer.notifications.filter(
                kind=Notification.Kind.NEW_APPLICANT
            ).count(),
            1,
        )

    def test_applying_twice_is_rejected(self):
        Application.objects.create(job=self.job, applicant=self.seeker)
        self.client.force_authenticate(self.seeker)
        response = self.client.post(reverse('job-apply', args=[self.job.id]))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_apply_to_an_unapproved_job(self):
        self.client.force_authenticate(self.seeker)
        response = self.client.post(reverse('job-apply', args=[self.pending_job.id]))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_employer_cannot_apply(self):
        self.client.force_authenticate(self.employer)
        response = self.client.post(reverse('job-apply', args=[self.job.id]))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_applying_requires_authentication(self):
        response = self.client.post(reverse('job-apply', args=[self.job.id]))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ApplicationListTests(APITestCase):
    def setUp(self):
        self.employer = make_user('employer@example.com', User.Role.EMPLOYER)
        EmployerProfile.objects.create(user=self.employer, company_name='CodeLabs')
        self.seeker = make_user('seeker@example.com', User.Role.SEEKER, 'Maryam Abaza')
        self.other_seeker = make_user('other@example.com', User.Role.SEEKER, 'Layan')

        self.job = Job.objects.create(
            employer=self.employer,
            title='Frontend Developer',
            description='Build React interfaces.',
            location='Remote',
            status=Job.Status.APPROVED,
        )
        self.application = Application.objects.create(
            job=self.job, applicant=self.seeker
        )

    def test_seeker_only_sees_their_own_applications(self):
        self.client.force_authenticate(self.other_seeker)
        self.assertEqual(self.client.get(reverse('application-list')).data['count'], 0)

        self.client.force_authenticate(self.seeker)
        response = self.client.get(reverse('application-list'))
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['title'], 'Frontend Developer')

    def test_employer_sees_applicants_for_their_own_job(self):
        self.client.force_authenticate(self.employer)
        response = self.client.get(reverse('job-applications', args=[self.job.id]))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['results'][0]['name'], 'Maryam Abaza')
        self.assertEqual(response.data['results'][0]['email'], 'seeker@example.com')

    def test_employer_cannot_see_applicants_for_another_employers_job(self):
        intruder = make_user('intruder@example.com', User.Role.EMPLOYER)
        EmployerProfile.objects.create(user=intruder, company_name='PixelWorks')
        self.client.force_authenticate(intruder)
        response = self.client.get(reverse('job-applications', args=[self.job.id]))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class ApplicationDecisionTests(APITestCase):
    def setUp(self):
        self.employer = make_user('employer@example.com', User.Role.EMPLOYER)
        EmployerProfile.objects.create(user=self.employer, company_name='CodeLabs')
        self.seeker = make_user('seeker@example.com', User.Role.SEEKER, 'Maryam Abaza')

        self.job = Job.objects.create(
            employer=self.employer,
            title='Frontend Developer',
            description='Build React interfaces.',
            location='Remote',
            status=Job.Status.APPROVED,
        )
        self.application = Application.objects.create(
            job=self.job, applicant=self.seeker
        )
        self.url = reverse('application-decide', args=[self.application.id])

    def test_acceptance_updates_status_and_notifies_the_applicant(self):
        self.client.force_authenticate(self.employer)
        response = self.client.post(
            self.url,
            {'status': Application.Status.ACCEPTED, 'message': 'We are pleased...'},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, Application.Status.ACCEPTED)
        self.assertEqual(self.application.decision_message, 'We are pleased...')
        self.assertIsNotNone(self.application.decided_at)

        notification = self.seeker.notifications.get()
        self.assertEqual(notification.kind, Notification.Kind.APPLICATION_UPDATE)
        self.assertIn('accepted', notification.title)

    def test_rejection_notifies_the_applicant(self):
        self.client.force_authenticate(self.employer)
        self.client.post(self.url, {'status': Application.Status.REJECTED})

        self.application.refresh_from_db()
        self.assertEqual(self.application.status, Application.Status.REJECTED)
        self.assertIn('rejected', self.seeker.notifications.get().title)

    def test_another_employer_cannot_decide(self):
        intruder = make_user('intruder@example.com', User.Role.EMPLOYER)
        EmployerProfile.objects.create(user=intruder, company_name='PixelWorks')
        self.client.force_authenticate(intruder)
        response = self.client.post(self.url, {'status': Application.Status.ACCEPTED})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_seeker_cannot_decide_on_their_own_application(self):
        self.client.force_authenticate(self.seeker)
        response = self.client.post(self.url, {'status': Application.Status.ACCEPTED})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_an_application_cannot_be_decided_twice(self):
        self.client.force_authenticate(self.employer)
        self.client.post(self.url, {'status': Application.Status.ACCEPTED})
        response = self.client.post(self.url, {'status': Application.Status.REJECTED})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_applicant_can_withdraw_before_a_decision(self):
        """FR38 — withdrawing an application."""
        self.client.force_authenticate(self.seeker)
        response = self.client.post(
            reverse('application-withdraw', args=[self.application.id])
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, Application.Status.WITHDRAWN)
        self.assertIsNotNone(self.application.withdrawn_at)
        # The record is kept, not deleted.
        self.assertTrue(Application.objects.filter(pk=self.application.id).exists())

    def test_withdrawing_notifies_the_employer(self):
        self.client.force_authenticate(self.seeker)
        self.client.post(reverse('application-withdraw', args=[self.application.id]))
        self.assertTrue(
            self.employer.notifications.filter(title__contains='withdrew').exists()
        )

    def test_cannot_withdraw_after_a_decision(self):
        self.application.status = Application.Status.ACCEPTED
        self.application.save(update_fields=['status'])

        self.client.force_authenticate(self.seeker)
        response = self.client.post(
            reverse('application-withdraw', args=[self.application.id])
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_withdraw_twice(self):
        self.client.force_authenticate(self.seeker)
        self.client.post(reverse('application-withdraw', args=[self.application.id]))
        response = self.client.post(
            reverse('application-withdraw', args=[self.application.id])
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_only_the_applicant_can_withdraw(self):
        intruder = make_user('intruder@example.com', User.Role.SEEKER)
        self.client.force_authenticate(intruder)
        response = self.client.post(
            reverse('application-withdraw', args=[self.application.id])
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_employer_cannot_decide_on_a_withdrawn_application(self):
        self.client.force_authenticate(self.seeker)
        self.client.post(reverse('application-withdraw', args=[self.application.id]))

        self.client.force_authenticate(self.employer)
        response = self.client.post(self.url, {'status': Application.Status.ACCEPTED})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_pending_is_not_an_allowed_decision(self):
        self.client.force_authenticate(self.employer)
        response = self.client.post(self.url, {'status': Application.Status.PENDING})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
