from rest_framework import serializers

from .models import Assessment, AssessmentAttempt, Choice, Course, CourseRegistration, Question


class CourseSerializer(serializers.ModelSerializer):
    is_registered = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = [
            'id',
            'title',
            'provider',
            'location',
            'duration',
            'start_date',
            'description',
            'source',
            'external_url',
            'is_registered',
        ]

    def get_is_registered(self, obj):
        """Lets the card show the registered badge straight away on load."""
        request = self.context.get('request')
        if request is None or not request.user.is_authenticated:
            return False
        return obj.registrations.filter(user=request.user).exists()


class CourseRegistrationSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source='course.title', read_only=True)

    class Meta:
        model = CourseRegistration
        fields = [
            'id',
            'course',
            'course_title',
            'full_name',
            'email',
            'status',
            'created_at',
        ]
        read_only_fields = ['course', 'status', 'created_at']


class ChoiceSerializer(serializers.ModelSerializer):
    """Deliberately omits `is_correct` — grading happens on the server."""

    class Meta:
        model = Choice
        fields = ['id', 'text']


class QuestionSerializer(serializers.ModelSerializer):
    choices = ChoiceSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = ['id', 'text', 'choices']


class AssessmentListSerializer(serializers.ModelSerializer):
    question_count = serializers.IntegerField(source='questions_total', read_only=True)
    best_score = serializers.SerializerMethodField()

    class Meta:
        model = Assessment
        fields = [
            'id',
            'title',
            'skill_area',
            'description',
            'question_count',
            'best_score',
        ]

    def get_best_score(self, obj):
        """The seeker's highest score so far, or null if never attempted."""
        request = self.context.get('request')
        if request is None or not request.user.is_authenticated:
            return None
        best = (
            obj.attempts.filter(user=request.user)
            .order_by('-score')
            .values_list('score', flat=True)
            .first()
        )
        return best


class AssessmentDetailSerializer(AssessmentListSerializer):
    questions = QuestionSerializer(many=True, read_only=True)

    class Meta(AssessmentListSerializer.Meta):
        fields = AssessmentListSerializer.Meta.fields + ['questions']


class SubmitAssessmentSerializer(serializers.Serializer):
    """Body shape: {"answers": {"<question_id>": <choice_id>}}."""

    answers = serializers.DictField(child=serializers.IntegerField())

    def validate_answers(self, value):
        try:
            return {int(question_id): choice_id for question_id, choice_id in value.items()}
        except (TypeError, ValueError):
            raise serializers.ValidationError('Question ids must be numbers.')


class AssessmentAttemptSerializer(serializers.ModelSerializer):
    assessment_title = serializers.CharField(source='assessment.title', read_only=True)
    skill_area = serializers.CharField(source='assessment.skill_area', read_only=True)
    passed = serializers.BooleanField(read_only=True)

    class Meta:
        model = AssessmentAttempt
        fields = [
            'id',
            'assessment',
            'assessment_title',
            'skill_area',
            'score',
            'correct_count',
            'total_questions',
            'passed',
            'created_at',
        ]
