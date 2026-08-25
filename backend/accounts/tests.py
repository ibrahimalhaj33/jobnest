import datetime
import re

from django.core import mail
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import EmployerProfile, Resume, SeekerProfile, TwoFactorCode, User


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


class ChangePasswordTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='seeker@example.com',
            password='original-pass-123',
            full_name='Test Seeker',
        )
        self.url = reverse('change-password')
        self.payload = {
            'current_password': 'original-pass-123',
            'new_password': 'replacement-pass-456',
            'new_password_confirm': 'replacement-pass-456',
        }

    def test_password_can_be_changed(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(self.url, self.payload)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('replacement-pass-456'))
        self.assertFalse(self.user.check_password('original-pass-123'))

    def test_a_fresh_token_is_returned_so_the_caller_stays_signed_in(self):
        login = self.client.post(
            reverse('login'),
            {'email': 'seeker@example.com', 'password': 'original-pass-123'},
        )
        old_token = login.data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {old_token}')

        response = self.client.post(self.url, self.payload)
        new_token = response.data['token']
        self.assertNotEqual(new_token, old_token)

        # The old token must be rejected, the new one accepted.
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {old_token}')
        self.assertEqual(
            self.client.get(reverse('me')).status_code, status.HTTP_401_UNAUTHORIZED
        )
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {new_token}')
        self.assertEqual(self.client.get(reverse('me')).status_code, status.HTTP_200_OK)

    def test_wrong_current_password_is_rejected(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(
            self.url, {**self.payload, 'current_password': 'not-my-password'}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('current_password', response.data)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('original-pass-123'))

    def test_mismatched_confirmation_is_rejected(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(
            self.url, {**self.payload, 'new_password_confirm': 'something-else-789'}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('new_password_confirm', response.data)

    def test_weak_new_password_is_rejected(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(
            self.url,
            {**self.payload, 'new_password': 'abc', 'new_password_confirm': 'abc'},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('new_password', response.data)

    def test_reusing_the_current_password_is_rejected(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(
            self.url,
            {
                'current_password': 'original-pass-123',
                'new_password': 'original-pass-123',
                'new_password_confirm': 'original-pass-123',
            },
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_changing_a_password_requires_authentication(self):
        self.assertEqual(
            self.client.post(self.url, self.payload).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )


class TwoFactorTests(APITestCase):
    """FR36 — a one-time code emailed at sign-in."""

    def setUp(self):
        self.user = User.objects.create_user(
            email='seeker@example.com',
            password='strong-pass-123',
            full_name='Test Seeker',
        )
        self.credentials = {'email': 'seeker@example.com', 'password': 'strong-pass-123'}

    def _enable(self):
        """Turn the feature on the way the interface does."""
        self.client.force_authenticate(self.user)
        challenge = self.client.post(reverse('2fa-enable')).data['challenge']
        code = self._latest_code()
        self.client.post(reverse('2fa-confirm'), {'challenge': challenge, 'code': code})
        self.user.refresh_from_db()
        self.client.force_authenticate(None)

    def _latest_code(self):
        """Read the code out of the email the console backend captured."""
        body = mail.outbox[-1].body
        return re.search(r'\b(\d{6})\b', body).group(1)

    def test_login_without_two_factor_returns_a_token_directly(self):
        response = self.client.post(reverse('login'), self.credentials)
        self.assertIn('token', response.data)
        self.assertNotIn('two_factor_required', response.data)

    def test_enabling_requires_a_code_from_email(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(reverse('2fa-enable'))

        self.assertIn('challenge', response.data)
        # The address is only partly shown.
        self.assertNotIn('seeker@example.com', response.data['sent_to'])
        self.assertEqual(len(mail.outbox), 1)

        self.user.refresh_from_db()
        self.assertFalse(self.user.two_factor_enabled)  # not on until confirmed

        confirm = self.client.post(
            reverse('2fa-confirm'),
            {'challenge': response.data['challenge'], 'code': self._latest_code()},
        )
        self.assertEqual(confirm.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.two_factor_enabled)

    def test_login_asks_for_a_code_once_enabled(self):
        self._enable()
        mail.outbox.clear()

        response = self.client.post(reverse('login'), self.credentials)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['two_factor_required'])
        # Crucially, no session is handed out at this point.
        self.assertNotIn('token', response.data)
        self.assertEqual(len(mail.outbox), 1)

    def test_a_correct_code_completes_the_sign_in(self):
        self._enable()
        mail.outbox.clear()

        challenge = self.client.post(reverse('login'), self.credentials).data['challenge']
        response = self.client.post(
            reverse('login-verify'), {'challenge': challenge, 'code': self._latest_code()}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)

    def test_a_wrong_code_is_rejected(self):
        self._enable()
        mail.outbox.clear()
        challenge = self.client.post(reverse('login'), self.credentials).data['challenge']

        response = self.client.post(
            reverse('login-verify'), {'challenge': challenge, 'code': '000000'}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertNotIn('token', response.data)

    def test_a_code_works_only_once(self):
        self._enable()
        mail.outbox.clear()
        challenge = self.client.post(reverse('login'), self.credentials).data['challenge']
        code = self._latest_code()

        self.client.post(reverse('login-verify'), {'challenge': challenge, 'code': code})
        again = self.client.post(
            reverse('login-verify'), {'challenge': challenge, 'code': code}
        )
        self.assertEqual(again.status_code, status.HTTP_400_BAD_REQUEST)

    def test_a_code_gives_up_after_repeated_wrong_guesses(self):
        self._enable()
        mail.outbox.clear()
        challenge = self.client.post(reverse('login'), self.credentials).data['challenge']
        code = self._latest_code()

        for _ in range(TwoFactorCode.MAX_ATTEMPTS):
            self.client.post(
                reverse('login-verify'), {'challenge': challenge, 'code': '111111'}
            )

        # Even the right code no longer works once the attempts are spent.
        response = self.client.post(
            reverse('login-verify'), {'challenge': challenge, 'code': code}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_an_expired_code_is_rejected(self):
        self._enable()
        mail.outbox.clear()
        challenge = self.client.post(reverse('login'), self.credentials).data['challenge']
        code = self._latest_code()

        record = TwoFactorCode.objects.get(challenge=challenge)
        record.expires_at = timezone.now() - datetime.timedelta(minutes=1)
        record.save(update_fields=['expires_at'])

        response = self.client.post(
            reverse('login-verify'), {'challenge': challenge, 'code': code}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('expired', response.data['detail'].lower())

    def test_the_code_is_not_stored_in_plain_text(self):
        self._enable()
        mail.outbox.clear()
        challenge = self.client.post(reverse('login'), self.credentials).data['challenge']
        code = self._latest_code()

        record = TwoFactorCode.objects.get(challenge=challenge)
        self.assertNotIn(code, record.code_hash)

    def test_requesting_a_new_code_invalidates_the_previous_one(self):
        self._enable()
        mail.outbox.clear()

        first = self.client.post(reverse('login'), self.credentials).data['challenge']
        first_code = self._latest_code()
        self.client.post(reverse('login'), self.credentials)  # ask again

        response = self.client.post(
            reverse('login-verify'), {'challenge': first, 'code': first_code}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_turning_it_off_needs_the_password(self):
        self._enable()
        self.client.force_authenticate(self.user)

        wrong = self.client.post(reverse('2fa-disable'), {'password': 'not-my-password'})
        self.assertEqual(wrong.status_code, status.HTTP_400_BAD_REQUEST)
        self.user.refresh_from_db()
        self.assertTrue(self.user.two_factor_enabled)

        right = self.client.post(reverse('2fa-disable'), {'password': 'strong-pass-123'})
        self.assertEqual(right.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertFalse(self.user.two_factor_enabled)

    def test_an_enable_code_cannot_be_used_to_sign_in(self):
        # Codes are bound to their purpose, so one cannot be replayed as another.
        self.client.force_authenticate(self.user)
        challenge = self.client.post(reverse('2fa-enable')).data['challenge']
        code = self._latest_code()
        self.client.force_authenticate(None)

        response = self.client.post(
            reverse('login-verify'), {'challenge': challenge, 'code': code}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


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
