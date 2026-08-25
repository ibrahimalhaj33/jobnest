from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.generics import RetrieveUpdateAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .github import GitHubError, build_experience_summary, fetch_profile
from .models import EmployerProfile, Resume, SeekerProfile, TwoFactorCode, User
from .pdf import DEFAULT_TEMPLATE, TEMPLATES, build_resume_pdf
from .permissions import IsEmployer, IsSeeker
from .two_factor import consume, send_code
from .serializers import (
    ChangePasswordSerializer,
    DeleteAccountSerializer,
    DisableTwoFactorSerializer,
    TwoFactorVerifySerializer,
    EmployerProfileSerializer,
    LoginSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    ResumeSerializer,
    SeekerProfileSerializer,
    UserSerializer,
)


def _mask_email(email):
    """Show enough of the address to recognise it, not enough to reveal it."""
    name, _, domain = email.partition('@')
    visible = name[:2] if len(name) > 2 else name[:1]
    return f'{visible}{"*" * max(len(name) - len(visible), 1)}@{domain}'


def _auth_response(user, http_status=status.HTTP_200_OK):
    """Return the token plus the user record, the payload the client stores."""
    token, _ = Token.objects.get_or_create(user=user)
    return Response(
        {'token': token.key, 'user': UserSerializer(user).data},
        status=http_status,
    )


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return _auth_response(user, status.HTTP_201_CREATED)


class LoginView(APIView):
    """
    Sign in with an email and password.

    When the account has two-factor authentication turned on, no token is
    returned here. A code is emailed instead, and the caller finishes at
    `/api/auth/login/verify/` with the challenge from this response.
    """

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']

        if user.two_factor_enabled:
            record = send_code(user, TwoFactorCode.Purpose.LOGIN)
            return Response(
                {
                    'two_factor_required': True,
                    'challenge': str(record.challenge),
                    'sent_to': _mask_email(user.email),
                    'detail': 'We sent a sign-in code to your email.',
                },
                status=status.HTTP_200_OK,
            )

        return _auth_response(user)


class LoginVerifyView(APIView):
    """Second step of signing in: exchange a valid code for a token."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = TwoFactorVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user, reason = consume(
            serializer.validated_data['challenge'],
            serializer.validated_data['code'],
            TwoFactorCode.Purpose.LOGIN,
        )
        if user is None:
            return Response({'detail': reason}, status=status.HTTP_400_BAD_REQUEST)

        return _auth_response(user)


class TwoFactorEnableView(APIView):
    """Send a code to confirm the address before turning the feature on."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        if request.user.two_factor_enabled:
            return Response(
                {'detail': 'Two-factor authentication is already on.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        record = send_code(request.user, TwoFactorCode.Purpose.ENABLE)
        return Response(
            {
                'challenge': str(record.challenge),
                'sent_to': _mask_email(request.user.email),
                'detail': 'We sent a confirmation code to your email.',
            }
        )


class TwoFactorConfirmView(APIView):
    """Turn the feature on once the emailed code checks out."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = TwoFactorVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user, reason = consume(
            serializer.validated_data['challenge'],
            serializer.validated_data['code'],
            TwoFactorCode.Purpose.ENABLE,
        )
        if user is None:
            return Response({'detail': reason}, status=status.HTTP_400_BAD_REQUEST)
        if user != request.user:
            return Response(
                {'detail': 'That code belongs to a different account.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.two_factor_enabled = True
        user.save(update_fields=['two_factor_enabled'])
        return Response(
            {'detail': 'Two-factor authentication is on.', 'user': UserSerializer(user).data}
        )


class TwoFactorDisableView(APIView):
    """Turn it off, confirming with the account password first."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = DisableTwoFactorSerializer(
            data=request.data, context={'request': request}
        )
        serializer.is_valid(raise_exception=True)

        user = request.user
        user.two_factor_enabled = False
        user.save(update_fields=['two_factor_enabled'])
        TwoFactorCode.objects.filter(user=user, used_at__isnull=True).delete()

        return Response(
            {'detail': 'Two-factor authentication is off.', 'user': UserSerializer(user).data}
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    """Read, update or deactivate the signed-in account."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request):
        serializer = DeleteAccountSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Deactivate rather than erase, so the jobs and applications that
        # reference this account stay consistent.
        user = request.user
        user.is_active = False
        user.save(update_fields=['is_active'])
        Token.objects.filter(user=user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ChangePasswordView(APIView):
    """
    Change the password without going through the email reset flow.

    Every existing token is discarded so other devices are signed out, and a
    fresh one is returned so the device making the change stays signed in.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data, context={'request': request}
        )
        serializer.is_valid(raise_exception=True)

        user = request.user
        user.set_password(serializer.validated_data['new_password'])
        user.save(update_fields=['password'])

        Token.objects.filter(user=user).delete()
        token = Token.objects.create(user=user)
        return Response({'detail': 'Your password has been changed.', 'token': token.key})


class SeekerProfileView(RetrieveUpdateAPIView):
    serializer_class = SeekerProfileSerializer
    permission_classes = [IsAuthenticated, IsSeeker]

    def get_object(self):
        profile, _ = SeekerProfile.objects.get_or_create(user=self.request.user)
        return profile


class EmployerProfileView(RetrieveUpdateAPIView):
    serializer_class = EmployerProfileSerializer
    permission_classes = [IsAuthenticated, IsEmployer]

    def get_object(self):
        profile, _ = EmployerProfile.objects.get_or_create(
            user=self.request.user,
            defaults={'company_name': self.request.user.full_name},
        )
        return profile


class ResumeView(RetrieveUpdateAPIView):
    """The resume builder reads and saves through this single endpoint."""

    serializer_class = ResumeSerializer
    permission_classes = [IsAuthenticated, IsSeeker]

    def get_object(self):
        resume, _ = Resume.objects.get_or_create(
            user=self.request.user,
            defaults={'full_name': self.request.user.full_name},
        )
        return resume


class ResumePdfView(APIView):
    """
    Download the seeker's resume as a PDF file.

    `?template=classic|modern|compact` chooses the layout; an unknown value
    falls back to the default rather than failing the download.
    """

    permission_classes = [IsAuthenticated, IsSeeker]

    def get(self, request):
        resume, _ = Resume.objects.get_or_create(
            user=request.user,
            defaults={'full_name': request.user.full_name},
        )

        template = request.query_params.get('template', DEFAULT_TEMPLATE)
        filename = (resume.full_name or request.user.full_name).replace(' ', '_')
        response = HttpResponse(
            build_resume_pdf(resume, template), content_type='application/pdf'
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}_CV.pdf"'
        return response


class ResumeTemplatesView(APIView):
    """The layouts available for the resume export."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(
            [
                {
                    'value': key,
                    'label': template['label'],
                    'description': template['description'],
                }
                for key, template in TEMPLATES.items()
            ]
        )


class GitHubImportView(APIView):
    """
    Read a public GitHub profile and offer it as resume content.

    The import is returned for the seeker to review; nothing is saved until
    they choose to keep it.
    """

    permission_classes = [IsAuthenticated, IsSeeker]

    def post(self, request):
        username = request.data.get('username', '')

        try:
            profile = fetch_profile(username)
        except GitHubError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        # Remember the username so the profile screen keeps it.
        SeekerProfile.objects.update_or_create(
            user=request.user, defaults={'github_username': profile['username']}
        )

        return Response(
            {
                'profile': profile,
                'suggested': {
                    'job_title': profile['bio'][:150],
                    'skills': ', '.join(profile['languages'][:10]),
                    'experience': build_experience_summary(profile),
                },
            }
        )


class PublicCompanyView(APIView):
    """
    A company's public page: its profile plus the jobs it has published.

    Any signed-in user can read this, which is what makes a posting's company
    name worth clicking.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, employer_id):
        from jobs.models import Job
        from jobs.serializers import JobSerializer

        profile = get_object_or_404(
            EmployerProfile.objects.select_related('user'),
            user_id=employer_id,
            user__is_active=True,
        )
        jobs = Job.objects.filter(
            employer_id=employer_id, status=Job.Status.APPROVED
        ).select_related('employer__employer_profile')

        return Response(
            {
                'employer_id': employer_id,
                'company_name': profile.company_name,
                'company_location': profile.company_location,
                'company_website': profile.company_website,
                'about': profile.about,
                'contact_name': profile.user.full_name,
                'open_jobs': JobSerializer(jobs, many=True).data,
            }
        )


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = User.objects.filter(email__iexact=serializer.validated_data['email']).first()
        if user is not None:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            reset_url = f'{settings.FRONTEND_URL}/reset-password?uid={uid}&token={token}'
            send_mail(
                subject='Reset your JobNest password',
                message=(
                    f'Hello {user.full_name},\n\n'
                    f'Use the link below to choose a new password. '
                    f'It can only be used once and expires in 24 hours.\n\n{reset_url}\n'
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
            )

        # Always the same reply, so the endpoint cannot be used to discover
        # which email addresses are registered.
        return Response(
            {'detail': 'If that email is registered, a reset link has been sent.'}
        )


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            user = User.objects.get(pk=force_str(urlsafe_base64_decode(data['uid'])))
        except (User.DoesNotExist, ValueError, TypeError, OverflowError):
            return Response(
                {'detail': 'This reset link is not valid.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not default_token_generator.check_token(user, data['token']):
            return Response(
                {'detail': 'This reset link has expired or already been used.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(data['new_password'])
        user.save(update_fields=['password'])
        Token.objects.filter(user=user).delete()  # force a fresh sign-in
        return Response({'detail': 'Your password has been updated.'})
