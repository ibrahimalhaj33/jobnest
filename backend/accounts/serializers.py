from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from .models import EmployerProfile, Resume, SeekerProfile, User


class SeekerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = SeekerProfile
        fields = [
            'headline',
            'phone',
            'location',
            'github_username',
            'linkedin_url',
            'notify_new_job',
            'notify_application_update',
            'notify_weekly_summary',
        ]


class EmployerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmployerProfile
        fields = [
            'company_name',
            'company_location',
            'company_website',
            'about',
            'notify_new_applicant',
            'notify_job_reviewed',
            'notify_weekly_summary',
        ]


class UserSerializer(serializers.ModelSerializer):
    """The shape returned by login, register and `/api/auth/me/`."""

    seeker_profile = SeekerProfileSerializer(read_only=True)
    employer_profile = EmployerProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            'id',
            'full_name',
            'email',
            'role',
            'two_factor_enabled',
            'date_joined',
            'seeker_profile',
            'employer_profile',
        ]
        read_only_fields = [
            'id',
            'email',
            'role',
            'two_factor_enabled',
            'date_joined',
        ]


class RegisterSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=120)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    password_confirm = serializers.CharField(write_only=True)
    role = serializers.ChoiceField(
        choices=[User.Role.SEEKER, User.Role.EMPLOYER],
        default=User.Role.SEEKER,
    )
    # Required when signing up as an employer, since a posting always carries
    # the company name of the employer who created it.
    company_name = serializers.CharField(max_length=150, required=False, allow_blank=True)

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('An account with this email already exists.')
        return value.lower()

    def validate_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages))
        return value

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError(
                {'password_confirm': 'The two passwords do not match.'}
            )
        if attrs['role'] == User.Role.EMPLOYER and not attrs.get('company_name', '').strip():
            raise serializers.ValidationError(
                {'company_name': 'A company name is required for employer accounts.'}
            )
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        company_name = validated_data.pop('company_name', '').strip()
        validated_data.pop('password_confirm')

        user = User.objects.create_user(
            email=validated_data['email'],
            password=validated_data['password'],
            full_name=validated_data['full_name'],
            role=validated_data['role'],
        )

        # Create the profile that matches the chosen role so later screens
        # never have to deal with a missing record.
        if user.is_employer:
            EmployerProfile.objects.create(user=user, company_name=company_name)
        else:
            SeekerProfile.objects.create(user=user)
            Resume.objects.create(user=user, full_name=user.full_name)

        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = authenticate(
            request=self.context.get('request'),
            username=attrs['email'].lower(),
            password=attrs['password'],
        )
        if user is None:
            # Deliberately vague so the response does not reveal whether the
            # email exists.
            raise serializers.ValidationError(
                {'detail': 'Invalid credentials. Please try again.'}
            )
        attrs['user'] = user
        return attrs


class TwoFactorVerifySerializer(serializers.Serializer):
    """Second step of signing in, or of turning the feature on."""

    challenge = serializers.UUIDField()
    code = serializers.CharField(max_length=10)


class DisableTwoFactorSerializer(serializers.Serializer):
    """Turning it off asks for the password, so a borrowed session cannot."""

    password = serializers.CharField(write_only=True)

    def validate_password(self, value):
        if not self.context['request'].user.check_password(value):
            raise serializers.ValidationError('Your password is not correct.')
        return value


class ResumeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Resume
        fields = [
            'full_name',
            'job_title',
            'experience',
            'education',
            'skills',
            'training',
            'projects',
            'languages',
            'interests',
            'updated_at',
        ]
        read_only_fields = ['updated_at']


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True)

    def validate_new_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages))
        return value


class ChangePasswordSerializer(serializers.Serializer):
    """Change the password of the signed-in account."""

    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)
    new_password_confirm = serializers.CharField(write_only=True)

    def validate_current_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Your current password is not correct.')
        return value

    def validate_new_password(self, value):
        try:
            validate_password(value, user=self.context['request'].user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages))
        return value

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError(
                {'new_password_confirm': 'The two passwords do not match.'}
            )
        if attrs['current_password'] == attrs['new_password']:
            raise serializers.ValidationError(
                {'new_password': 'The new password must be different from the old one.'}
            )
        return attrs


class DeleteAccountSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True)
