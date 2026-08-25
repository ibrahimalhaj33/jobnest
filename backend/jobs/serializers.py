from rest_framework import serializers

from .models import Job, SavedJob


class JobSerializer(serializers.ModelSerializer):
    """
    The read shape for a job.

    `company` and `salary` are computed so the client keeps rendering the same
    strings it always has, while the database stores the parts separately.
    """

    company = serializers.CharField(read_only=True)
    employer_id = serializers.IntegerField(read_only=True)
    salary = serializers.CharField(source='salary_display', read_only=True)
    match = serializers.SerializerMethodField()
    matched_skills = serializers.SerializerMethodField()
    application_count = serializers.SerializerMethodField()

    class Meta:
        model = Job
        fields = [
            'id',
            'title',
            'description',
            'company',
            'employer_id',
            'location',
            'salary',
            'salary_min',
            'salary_max',
            'currency',
            'salary_period',
            'status',
            'review_note',
            'match',
            'matched_skills',
            'application_count',
            'created_at',
        ]
        read_only_fields = ['status', 'review_note', 'created_at']

    def get_match(self, obj):
        # Set by the recommendations endpoint; absent on ordinary listings.
        return getattr(obj, 'match_score', None)

    def get_matched_skills(self, obj):
        """The resume skills this job mentions, so the score can be explained."""
        return getattr(obj, 'matched_skills', [])

    def get_application_count(self, obj):
        # Annotated by the employer's own-jobs listing.
        return getattr(obj, 'application_count', None)

    def validate(self, attrs):
        salary_min = attrs.get('salary_min', getattr(self.instance, 'salary_min', None))
        salary_max = attrs.get('salary_max', getattr(self.instance, 'salary_max', None))
        if salary_min and salary_max and salary_min > salary_max:
            raise serializers.ValidationError(
                {'salary_max': 'The maximum salary cannot be lower than the minimum.'}
            )
        return attrs


class JobReviewSerializer(serializers.Serializer):
    """Body for the administrator's approve and reject actions."""

    review_note = serializers.CharField(required=False, allow_blank=True)


class SavedJobSerializer(serializers.ModelSerializer):
    job = JobSerializer(read_only=True)
    job_id = serializers.PrimaryKeyRelatedField(
        queryset=Job.objects.all(), source='job', write_only=True
    )

    class Meta:
        model = SavedJob
        fields = ['id', 'job', 'job_id', 'created_at']

    def validate_job_id(self, job):
        user = self.context['request'].user
        if SavedJob.objects.filter(user=user, job=job).exists():
            raise serializers.ValidationError('You have already saved this job.')
        return job
