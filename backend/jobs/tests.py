from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import EmployerProfile, Resume, User

from .models import Job, SavedJob
from .services import calculate_match_score, match_details


def make_user(email, role, full_name='Test User'):
    return User.objects.create_user(
        email=email, password='strong-pass-123', full_name=full_name, role=role
    )


class JobPostingTests(APITestCase):
    def setUp(self):
        self.employer = make_user('employer@example.com', User.Role.EMPLOYER)
        EmployerProfile.objects.create(user=self.employer, company_name='CodeLabs')
        self.other_employer = make_user('other@example.com', User.Role.EMPLOYER)
        EmployerProfile.objects.create(user=self.other_employer, company_name='PixelWorks')
        self.seeker = make_user('seeker@example.com', User.Role.SEEKER)

        self.payload = {
            'title': 'Frontend Developer',
            'description': 'Build React interfaces.',
            'location': 'Remote',
            'salary_min': 900,
            'salary_max': 1000,
        }

    def test_employer_can_post_a_job_and_it_starts_pending(self):
        self.client.force_authenticate(self.employer)
        response = self.client.post(reverse('job-list'), self.payload)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], Job.Status.PENDING)
        self.assertEqual(response.data['company'], 'CodeLabs')

    def test_seeker_cannot_post_a_job(self):
        self.client.force_authenticate(self.seeker)
        response = self.client.post(reverse('job-list'), self.payload)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_salary_range_is_validated(self):
        self.client.force_authenticate(self.employer)
        response = self.client.post(
            reverse('job-list'), {**self.payload, 'salary_min': 1000, 'salary_max': 500}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('salary_max', response.data)

    def test_employer_cannot_edit_another_employers_job(self):
        job = Job.objects.create(employer=self.employer, **self.payload)
        self.client.force_authenticate(self.other_employer)
        response = self.client.patch(
            reverse('job-detail', args=[job.id]), {'title': 'Hijacked'}
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_employer_can_edit_their_own_job(self):
        job = Job.objects.create(employer=self.employer, **self.payload)
        self.client.force_authenticate(self.employer)
        response = self.client.patch(
            reverse('job-detail', args=[job.id]), {'title': 'Senior Frontend Developer'}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        job.refresh_from_db()
        self.assertEqual(job.title, 'Senior Frontend Developer')

    def test_salary_display_rebuilds_the_expected_string(self):
        job = Job.objects.create(employer=self.employer, **self.payload)
        self.assertEqual(job.salary_display, '900-1000 JOD/month')

        job.salary_max = 900
        self.assertEqual(job.salary_display, '900 JOD/month')

        job.salary_min = job.salary_max = None
        self.assertEqual(job.salary_display, 'Not specified')


class JobModerationTests(APITestCase):
    def setUp(self):
        self.employer = make_user('employer@example.com', User.Role.EMPLOYER)
        EmployerProfile.objects.create(user=self.employer, company_name='CodeLabs')
        self.admin = make_user('admin@example.com', User.Role.ADMIN)
        self.seeker = make_user('seeker@example.com', User.Role.SEEKER)

        self.job = Job.objects.create(
            employer=self.employer,
            title='Frontend Developer',
            description='Build React interfaces.',
            location='Remote',
        )

    def test_pending_jobs_are_hidden_from_seekers(self):
        self.client.force_authenticate(self.seeker)
        response = self.client.get(reverse('job-list'))
        self.assertEqual(response.data['count'], 0)

    def test_seeker_cannot_reach_the_moderation_queue(self):
        self.client.force_authenticate(self.seeker)
        self.assertEqual(
            self.client.get(reverse('job-pending')).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_admin_sees_the_moderation_queue(self):
        self.client.force_authenticate(self.admin)
        response = self.client.get(reverse('job-pending'))
        self.assertEqual(response.data['count'], 1)

    def test_approval_publishes_the_job_and_notifies_the_employer(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(reverse('job-approve', args=[self.job.id]))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, Job.Status.APPROVED)
        self.assertEqual(self.job.reviewed_by, self.admin)
        self.assertEqual(self.employer.notifications.count(), 1)

        # Now visible to seekers.
        self.client.force_authenticate(self.seeker)
        self.assertEqual(self.client.get(reverse('job-list')).data['count'], 1)

    def test_rejection_records_the_note(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse('job-reject', args=[self.job.id]),
            {'review_note': 'Salary is missing.'},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, Job.Status.REJECTED)
        self.assertEqual(self.job.review_note, 'Salary is missing.')

    def test_a_job_cannot_be_reviewed_twice(self):
        self.client.force_authenticate(self.admin)
        self.client.post(reverse('job-approve', args=[self.job.id]))
        response = self.client.post(reverse('job-reject', args=[self.job.id]))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class MatchScoreTests(APITestCase):
    def setUp(self):
        self.employer = make_user('employer@example.com', User.Role.EMPLOYER)
        EmployerProfile.objects.create(user=self.employer, company_name='CodeLabs')
        self.seeker = make_user('seeker@example.com', User.Role.SEEKER)
        self.job = Job.objects.create(
            employer=self.employer,
            title='Frontend Developer',
            description='Work with React and CSS every day.',
            location='Remote',
            status=Job.Status.APPROVED,
        )

    def test_score_is_none_without_a_resume(self):
        self.assertIsNone(calculate_match_score(self.job, None))

    def test_score_is_none_when_no_skills_are_listed(self):
        resume = Resume.objects.create(user=self.seeker, skills='')
        self.assertIsNone(calculate_match_score(self.job, resume))

    def test_each_matched_skill_adds_points(self):
        # Both skills appear in the job, so 40 + 15 + 15.
        resume = Resume.objects.create(user=self.seeker, skills='React, CSS')
        score, matched = match_details(self.job, resume)
        self.assertEqual(score, 70)
        self.assertCountEqual(matched, ['react', 'css'])

    def test_score_is_floored_for_unrelated_skills(self):
        resume = Resume.objects.create(user=self.seeker, skills='Welding, Plumbing')
        self.assertEqual(calculate_match_score(self.job, resume), 40)

    def test_score_is_capped(self):
        resume = Resume.objects.create(
            user=self.seeker, skills='React, CSS, Work, Every, Day, Frontend, Developer'
        )
        self.assertEqual(calculate_match_score(self.job, resume), 99)

    def test_framework_suffix_is_ignored(self):
        # "React.js" on a resume should match a job that says "React".
        resume = Resume.objects.create(user=self.seeker, skills='React.js')
        score, matched = match_details(self.job, resume)
        self.assertEqual(score, 55)
        self.assertEqual(matched, ['react.js'])

    def test_bracketed_skills_are_matched_individually(self):
        job = Job.objects.create(
            employer=self.employer,
            title='Backend Developer',
            description='Java services and SQL.',
            location='Remote',
            status=Job.Status.APPROVED,
        )
        resume = Resume.objects.create(
            user=self.seeker, skills='Programming fundamentals (Java, C++)'
        )
        # The comma inside the brackets must not split the entry in two.
        self.assertEqual(resume.skill_list(), ['programming fundamentals (java, c++)'])
        self.assertEqual(calculate_match_score(job, resume), 55)

    def test_one_broad_word_does_not_match_a_phrase(self):
        # "design" alone must not be read as "Systems analysis and design".
        marketing = Job.objects.create(
            employer=self.employer,
            title='Marketing Assistant',
            description='Campaigns, reports and coordinating with the design team.',
            location='Amman, Jordan',
            status=Job.Status.APPROVED,
        )
        resume = Resume.objects.create(
            user=self.seeker, skills='Systems analysis and design'
        )
        self.assertEqual(calculate_match_score(marketing, resume), 40)

    def test_two_words_of_a_phrase_do_match(self):
        analyst = Job.objects.create(
            employer=self.employer,
            title='Systems Analyst',
            description='Systems analysis, design and documentation.',
            location='Amman, Jordan',
            status=Job.Status.APPROVED,
        )
        resume = Resume.objects.create(
            user=self.seeker, skills='Systems analysis and design'
        )
        self.assertEqual(calculate_match_score(analyst, resume), 55)

    def test_partial_words_do_not_match(self):
        job = Job.objects.create(
            employer=self.employer,
            title='Frontend Developer',
            description='JavaScript everywhere.',
            location='Remote',
            status=Job.Status.APPROVED,
        )
        # "Java" must not match inside "JavaScript".
        resume = Resume.objects.create(user=self.seeker, skills='Java')
        self.assertEqual(calculate_match_score(job, resume), 40)

    def test_recommendations_endpoint_reports_the_matched_skills(self):
        Resume.objects.create(user=self.seeker, skills='React, CSS')
        self.client.force_authenticate(self.seeker)
        response = self.client.get(reverse('job-recommended'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        top = response.data['results'][0]
        self.assertEqual(top['match'], 70)
        self.assertCountEqual(top['matched_skills'], ['react', 'css'])


class SavedJobTests(APITestCase):
    def setUp(self):
        self.employer = make_user('employer@example.com', User.Role.EMPLOYER)
        EmployerProfile.objects.create(user=self.employer, company_name='CodeLabs')
        self.seeker = make_user('seeker@example.com', User.Role.SEEKER)
        self.job = Job.objects.create(
            employer=self.employer,
            title='Frontend Developer',
            description='Build React interfaces.',
            location='Remote',
            status=Job.Status.APPROVED,
        )

    def test_seeker_can_save_a_job(self):
        self.client.force_authenticate(self.seeker)
        response = self.client.post(reverse('saved-job-list'), {'job_id': self.job.id})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(SavedJob.objects.filter(user=self.seeker, job=self.job).exists())

    def test_the_same_job_cannot_be_saved_twice(self):
        SavedJob.objects.create(user=self.seeker, job=self.job)
        self.client.force_authenticate(self.seeker)
        response = self.client.post(reverse('saved-job-list'), {'job_id': self.job.id})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_saved_jobs_are_private_to_their_owner(self):
        SavedJob.objects.create(user=self.seeker, job=self.job)
        other = make_user('other-seeker@example.com', User.Role.SEEKER)
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get(reverse('saved-job-list')).data['count'], 0)
