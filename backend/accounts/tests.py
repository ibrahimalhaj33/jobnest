from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import EmployerProfile, Resume, SeekerProfile, User


class RegistrationTests(APITestCase):
    def test_seeker_registration_returns_token_and_creates_profile(self):
        response = self.client.post(
            reverse('register'),
            {
                'full_name': 'Maryam Abaza',
                'email': 'Maryam@Example.com',
                'password': 'strong-pass-123',
                'password_confirm': 'strong-pass-123',
                'role': 'SEEKER',
            },
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('token', response.data)
        self.assertEqual(response.data['user']['role'], 'SEEKER')

        user = User.objects.get(email='maryam@example.com')  # normalised
        self.assertTrue(SeekerProfile.objects.filter(user=user).exists())
        self.assertTrue(Resume.objects.filter(user=user).exists())

    def test_employer_registration_requires_a_company_name(self):
        response = self.client.post(
            reverse('register'),
            {
                'full_name': 'Sami Haddad',
                'email': 'sami@codelabs.jo',
                'password': 'strong-pass-123',
                'password_confirm': 'strong-pass-123',
                'role': 'EMPLOYER',
            },
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('company_name', response.data)

    def test_employer_registration_creates_company_profile(self):
        response = self.client.post(
            reverse('register'),
            {
                'full_name': 'Sami Haddad',
                'email': 'sami@codelabs.jo',
                'password': 'strong-pass-123',
                'password_confirm': 'strong-pass-123',
                'role': 'EMPLOYER',
                'company_name': 'CodeLabs',
            },
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        profile = EmployerProfile.objects.get(user__email='sami@codelabs.jo')
        self.assertEqual(profile.company_name, 'CodeLabs')

    def test_mismatched_passwords_are_rejected(self):
        response = self.client.post(
            reverse('register'),
            {
                'full_name': 'Test User',
                'email': 'test@example.com',
                'password': 'strong-pass-123',
                'password_confirm': 'different-pass-123',
            },
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('password_confirm', response.data)

    def test_duplicate_email_is_rejected(self):
        User.objects.create_user(
            email='taken@example.com', password='strong-pass-123', full_name='Taken'
        )
        response = self.client.post(
            reverse('register'),
            {
                'full_name': 'Someone Else',
                'email': 'taken@example.com',
                'password': 'strong-pass-123',
                'password_confirm': 'strong-pass-123',
            },
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', response.data)


class AuthenticationTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='seeker@example.com',
            password='strong-pass-123',
            full_name='Test Seeker',
        )

    def test_login_with_valid_credentials(self):
        response = self.client.post(
            reverse('login'),
            {'email': 'seeker@example.com', 'password': 'strong-pass-123'},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)

    def test_login_with_invalid_credentials_is_rejected(self):
        response = self.client.post(
            reverse('login'),
            {'email': 'seeker@example.com', 'password': 'wrong-password'},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_me_requires_authentication(self):
        self.assertEqual(
            self.client.get(reverse('me')).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_me_returns_the_signed_in_account(self):
        self.client.force_authenticate(self.user)
        response = self.client.get(reverse('me'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], 'seeker@example.com')

    def test_logout_invalidates_the_token(self):
        login = self.client.post(
            reverse('login'),
            {'email': 'seeker@example.com', 'password': 'strong-pass-123'},
        )
        token = login.data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')

        self.assertEqual(
            self.client.post(reverse('logout')).status_code,
            status.HTTP_204_NO_CONTENT,
        )
        # The same token must no longer be accepted.
        self.assertEqual(
            self.client.get(reverse('me')).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_delete_account_deactivates_rather_than_erases(self):
        self.client.force_authenticate(self.user)
        response = self.client.delete(reverse('me'), {'reason': 'Found a job'})

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_active)


class ResumeTests(APITestCase):
    def setUp(self):
        self.seeker = User.objects.create_user(
            email='seeker@example.com',
            password='strong-pass-123',
            full_name='Test Seeker',
            role=User.Role.SEEKER,
        )
        self.employer = User.objects.create_user(
            email='employer@example.com',
            password='strong-pass-123',
            full_name='Test Employer',
            role=User.Role.EMPLOYER,
        )

    def test_resume_is_created_on_first_read(self):
        self.client.force_authenticate(self.seeker)
        response = self.client.get(reverse('resume'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(Resume.objects.filter(user=self.seeker).exists())

    def test_resume_can_be_saved(self):
        self.client.force_authenticate(self.seeker)
        response = self.client.put(
            reverse('resume'),
            {
                'full_name': 'Maryam Abaza',
                'job_title': 'Software Engineering Student',
                'experience': 'Internship at a local startup.',
                'skills': 'React, Python, Teamwork',
            },
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            Resume.objects.get(user=self.seeker).job_title,
            'Software Engineering Student',
        )

    def test_employer_cannot_access_the_resume_builder(self):
        self.client.force_authenticate(self.employer)
        self.assertEqual(
            self.client.get(reverse('resume')).status_code,
            status.HTTP_403_FORBIDDEN,
        )


class SkillParsingTests(APITestCase):
    def test_skills_are_split_and_normalised(self):
        user = User.objects.create_user(
            email='seeker@example.com', password='strong-pass-123', full_name='S'
        )
        resume = Resume.objects.create(user=user, skills='React,  PYTHON \n Teamwork,')
        self.assertEqual(resume.skill_list(), ['react', 'python', 'teamwork'])
