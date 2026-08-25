import datetime

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import Resume, User

from .models import Assessment, AssessmentAttempt, Choice, Course, Question


def make_user(email, role, full_name='Test User'):
    return User.objects.create_user(
        email=email, password='strong-pass-123', full_name=full_name, role=role
    )


class ResumePdfTests(APITestCase):
    """TC-13 — the resume builder produces a downloadable PDF."""

    def setUp(self):
        self.seeker = make_user('seeker@example.com', User.Role.SEEKER, 'Maryam Abaza')
        self.employer = make_user('employer@example.com', User.Role.EMPLOYER)

    def test_pdf_download_returns_a_pdf_file(self):
        Resume.objects.create(
            user=self.seeker,
            full_name='Maryam Abaza',
            job_title='Software Engineering Student',
            experience='Internship at a local startup.',
            skills='React, Python, Teamwork',
        )
        self.client.force_authenticate(self.seeker)
        response = self.client.get(reverse('resume-pdf'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('attachment;', response['Content-Disposition'])
        self.assertIn('.pdf', response['Content-Disposition'])

        # A real PDF starts with the %PDF- signature.
        self.assertTrue(response.content.startswith(b'%PDF-'))
        self.assertGreater(len(response.content), 800)

    def test_pdf_works_before_the_resume_has_been_filled_in(self):
        self.client.force_authenticate(self.seeker)
        response = self.client.get(reverse('resume-pdf'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.content.startswith(b'%PDF-'))

    def test_special_characters_do_not_break_the_export(self):
        Resume.objects.create(
            user=self.seeker,
            full_name='Maryam <Abaza> & Co',
            experience='Built A > B pipelines & tooling.',
            skills='C++, R&D',
        )
        self.client.force_authenticate(self.seeker)
        response = self.client.get(reverse('resume-pdf'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.content.startswith(b'%PDF-'))

    def test_employer_cannot_download_a_seeker_resume(self):
        self.client.force_authenticate(self.employer)
        self.assertEqual(
            self.client.get(reverse('resume-pdf')).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_pdf_requires_authentication(self):
        self.assertEqual(
            self.client.get(reverse('resume-pdf')).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )


class AssessmentTests(APITestCase):
    """TC-14 — the skill assessment grades answers and advises the seeker."""

    def setUp(self):
        self.seeker = make_user('seeker@example.com', User.Role.SEEKER)
        self.employer = make_user('employer@example.com', User.Role.EMPLOYER)

        self.assessment = Assessment.objects.create(
            title='React Fundamentals', skill_area='React'
        )
        self.correct_ids = []
        self.wrong_ids = []
        for i in range(4):
            question = Question.objects.create(
                assessment=self.assessment, text=f'Question {i}', order=i
            )
            right = Choice.objects.create(question=question, text='Right', is_correct=True)
            wrong = Choice.objects.create(question=question, text='Wrong', is_correct=False)
            self.correct_ids.append((question.id, right.id))
            self.wrong_ids.append((question.id, wrong.id))

        Course.objects.create(
            title='React for Beginners',
            provider='DevSchool',
            location='Online',
            duration='6 Weeks',
            start_date=datetime.date(2026, 6, 20),
        )

    def submit(self, pairs):
        return self.client.post(
            reverse('assessment-submit', args=[self.assessment.id]),
            {'answers': {str(q): c for q, c in pairs}},
            format='json',
        )

    def test_questions_never_reveal_the_correct_answer(self):
        self.client.force_authenticate(self.seeker)
        response = self.client.get(reverse('assessment-detail', args=[self.assessment.id]))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        body = str(response.data)
        self.assertNotIn('is_correct', body)
        self.assertEqual(len(response.data['questions']), 4)
        self.assertEqual(len(response.data['questions'][0]['choices']), 2)

    def test_all_correct_scores_one_hundred(self):
        self.client.force_authenticate(self.seeker)
        response = self.submit(self.correct_ids)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['score'], 100)
        self.assertEqual(response.data['correct_count'], 4)
        self.assertTrue(response.data['passed'])

    def test_all_wrong_scores_zero_and_suggests_a_course(self):
        self.client.force_authenticate(self.seeker)
        response = self.submit(self.wrong_ids)

        self.assertEqual(response.data['score'], 0)
        self.assertFalse(response.data['passed'])
        suggestions = response.data['suggestions']
        self.assertTrue(suggestions['messages'])
        self.assertEqual(
            suggestions['recommended_courses'][0]['title'], 'React for Beginners'
        )

    def test_partial_score_is_rounded_correctly(self):
        self.client.force_authenticate(self.seeker)
        response = self.submit(self.correct_ids[:3] + self.wrong_ids[3:])
        self.assertEqual(response.data['score'], 75)

    def test_unanswered_questions_count_as_wrong(self):
        self.client.force_authenticate(self.seeker)
        response = self.submit(self.correct_ids[:2])

        self.assertEqual(response.data['score'], 50)
        unanswered = [r for r in response.data['results'] if r['your_answer'] is None]
        self.assertEqual(len(unanswered), 2)

    def test_a_choice_from_another_question_is_not_accepted(self):
        # Answering question 0 with question 1's correct choice must not score.
        self.client.force_authenticate(self.seeker)
        foreign_choice = self.correct_ids[1][1]
        response = self.submit([(self.correct_ids[0][0], foreign_choice)])
        self.assertEqual(response.data['score'], 0)

    def test_results_explain_each_answer(self):
        self.client.force_authenticate(self.seeker)
        response = self.submit(self.wrong_ids)
        first = response.data['results'][0]

        self.assertEqual(first['your_answer'], 'Wrong')
        self.assertEqual(first['correct_answer'], 'Right')
        self.assertFalse(first['is_correct'])

    def test_an_attempt_is_recorded_and_listed(self):
        self.client.force_authenticate(self.seeker)
        self.submit(self.correct_ids)

        self.assertEqual(AssessmentAttempt.objects.filter(user=self.seeker).count(), 1)
        history = self.client.get(reverse('my-attempt-list'))
        self.assertEqual(history.data['count'], 1)
        self.assertEqual(history.data['results'][0]['score'], 100)

    def test_best_score_is_reported_on_the_list(self):
        self.client.force_authenticate(self.seeker)
        self.submit(self.wrong_ids)
        self.submit(self.correct_ids)

        response = self.client.get(reverse('assessment-list'))
        self.assertEqual(response.data['results'][0]['best_score'], 100)
        self.assertEqual(response.data['results'][0]['question_count'], 4)

    def test_employer_cannot_submit_an_attempt(self):
        self.client.force_authenticate(self.employer)
        self.assertEqual(self.submit(self.correct_ids).status_code, status.HTTP_403_FORBIDDEN)

    def test_assessment_requires_authentication(self):
        self.assertEqual(
            self.client.get(reverse('assessment-list')).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_empty_assessment_is_rejected(self):
        empty = Assessment.objects.create(title='Empty', skill_area='None')
        self.client.force_authenticate(self.seeker)
        response = self.client.post(
            reverse('assessment-submit', args=[empty.id]), {'answers': {}}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class CourseRegistrationTests(APITestCase):
    def setUp(self):
        self.seeker = make_user('seeker@example.com', User.Role.SEEKER, 'Maryam Abaza')
        self.course = Course.objects.create(
            title='UI/UX Design Basics',
            provider='TechUp Academy',
            location='Online',
            duration='4 Weeks',
            start_date=datetime.date(2026, 6, 10),
        )

    def test_seeker_can_register_for_a_course(self):
        self.client.force_authenticate(self.seeker)
        response = self.client.post(
            reverse('course-register', args=[self.course.id]),
            {'full_name': 'Maryam Abaza', 'email': 'maryam@example.com'},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], 'PENDING')

    def test_registering_twice_is_rejected(self):
        self.client.force_authenticate(self.seeker)
        payload = {'full_name': 'Maryam Abaza', 'email': 'maryam@example.com'}
        self.client.post(reverse('course-register', args=[self.course.id]), payload)
        response = self.client.post(
            reverse('course-register', args=[self.course.id]), payload
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_course_list_reports_registration_state(self):
        self.client.force_authenticate(self.seeker)
        self.assertFalse(
            self.client.get(reverse('course-list')).data['results'][0]['is_registered']
        )
        self.client.post(
            reverse('course-register', args=[self.course.id]),
            {'full_name': 'Maryam Abaza', 'email': 'maryam@example.com'},
        )
        self.assertTrue(
            self.client.get(reverse('course-list')).data['results'][0]['is_registered']
        )
