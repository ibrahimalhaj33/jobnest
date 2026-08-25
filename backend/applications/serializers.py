from rest_framework import serializers

from .models import Application, InterviewFeedback


class ApplicationSerializer(serializers.ModelSerializer):
    """
    The seeker's view of their own application.

    `title` and `company` are flattened onto the record because the progress
    trail shows them next to the status without loading the job separately.
    """

    title = serializers.CharField(source='job.title', read_only=True)
    company = serializers.CharField(source='job.company', read_only=True)
    job_id = serializers.IntegerField(source='job.id', read_only=True)
    employer_id = serializers.IntegerField(source='job.employer_id', read_only=True)
    has_feedback = serializers.SerializerMethodField()
    can_be_withdrawn = serializers.BooleanField(read_only=True)

    class Meta:
        model = Application
        fields = [
            'id',
            'job_id',
            'employer_id',
            'title',
            'company',
            'status',
            'decision_message',
            'decided_at',
            'withdrawn_at',
            'has_feedback',
            'can_be_withdrawn',
            'created_at',
        ]

    def get_has_feedback(self, obj):
        return hasattr(obj, 'interview_feedback')


class ApplicationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = ['cover_letter', 'cv_file']


class ApplicationForEmployerSerializer(serializers.ModelSerializer):
    """The employer's view: who applied, and the CV they attached."""

    name = serializers.CharField(source='applicant.full_name', read_only=True)
    email = serializers.EmailField(source='applicant.email', read_only=True)
    applicant_id = serializers.IntegerField(source='applicant.id', read_only=True)
    cv = serializers.SerializerMethodField()

    class Meta:
        model = Application
        fields = [
            'id',
            'applicant_id',
            'name',
            'email',
            'cv',
            'cover_letter',
            'status',
            'decision_message',
            'employer_rating',
            'employer_notes',
            'created_at',
        ]

    def get_cv(self, obj):
        """The stored file name, which is what the review list displays."""
        if not obj.cv_file:
            return None
        return obj.cv_file.name.rsplit('/', 1)[-1]


class ApplicationDecisionSerializer(serializers.Serializer):
    """Body for an employer accepting or rejecting an application."""

    status = serializers.ChoiceField(
        choices=[Application.Status.ACCEPTED, Application.Status.REJECTED]
    )
    message = serializers.CharField(required=False, allow_blank=True)


class CandidateRatingSerializer(serializers.ModelSerializer):
    """The employer's private 1-5 rating and notes about an applicant."""

    class Meta:
        model = Application
        fields = ['employer_rating', 'employer_notes']

    def validate_employer_rating(self, value):
        if value is not None and not 1 <= value <= 5:
            raise serializers.ValidationError('The rating must be between 1 and 5.')
        return value


class InterviewFeedbackSerializer(serializers.ModelSerializer):
    """The seeker's rating of how the interview process went."""

    job_title = serializers.CharField(source='application.job.title', read_only=True)
    company = serializers.CharField(source='application.job.company', read_only=True)

    class Meta:
        model = InterviewFeedback
        fields = [
            'id',
            'application',
            'job_title',
            'company',
            'rating',
            'comment',
            'would_recommend',
            'created_at',
        ]
        read_only_fields = ['application', 'created_at']

    def validate_rating(self, value):
        if not 1 <= value <= 5:
            raise serializers.ValidationError('The rating must be between 1 and 5.')
        return value
