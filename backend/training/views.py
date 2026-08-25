from django.db import IntegrityError
from django.db.models import Count
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import IsSeeker

from .models import Assessment, AssessmentAttempt, Course, CourseRegistration
from .serializers import (
    AssessmentAttemptSerializer,
    AssessmentDetailSerializer,
    AssessmentListSerializer,
    CourseRegistrationSerializer,
    CourseSerializer,
    SubmitAssessmentSerializer,
)
from .services import build_suggestions, grade_attempt


class CourseViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Training courses.

    Courses are maintained by administrators through the Django admin, so the
    API only needs to read them and to accept registrations.
    """

    serializer_class = CourseSerializer
    permission_classes = [IsAuthenticated]
    queryset = Course.objects.filter(is_active=True)
    search_fields = ['title', 'provider', 'location']
    ordering_fields = ['start_date', 'title']

    @action(
        detail=True,
        methods=['post'],
        permission_classes=[IsAuthenticated, IsSeeker],
    )
    def register(self, request, pk=None):
        course = self.get_object()

        if course.is_external:
            return Response(
                {
                    'detail': 'This course is hosted externally. Open the link to enrol.',
                    'external_url': course.external_url,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = CourseRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            registration = serializer.save(course=course, user=request.user)
        except IntegrityError:
            return Response(
                {'detail': 'You have already registered for this course.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            CourseRegistrationSerializer(registration).data,
            status=status.HTTP_201_CREATED,
        )


class MyRegistrationsView(viewsets.ReadOnlyModelViewSet):
    serializer_class = CourseRegistrationSerializer
    permission_classes = [IsAuthenticated, IsSeeker]

    def get_queryset(self):
        return CourseRegistration.objects.filter(
            user=self.request.user
        ).select_related('course')


class AssessmentViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Skill assessments.

    Questions are served without their correct answers; submitting an attempt
    is what grades it.
    """

    permission_classes = [IsAuthenticated]
    search_fields = ['title', 'skill_area']

    def get_queryset(self):
        # Annotated under a different name: the model already exposes a
        # `question_count` property, which an annotation cannot overwrite.
        # Ordering is explicit because an aggregate query does not inherit the
        # model's default ordering.
        return (
            Assessment.objects.filter(is_active=True)
            .annotate(questions_total=Count('questions', distinct=True))
            .order_by('title')
        )

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return AssessmentDetailSerializer
        return AssessmentListSerializer

    @action(
        detail=True,
        methods=['post'],
        permission_classes=[IsAuthenticated, IsSeeker],
    )
    def submit(self, request, pk=None):
        assessment = self.get_object()

        serializer = SubmitAssessmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        answers = serializer.validated_data['answers']

        outcome = grade_attempt(assessment, answers)
        if outcome['total_questions'] == 0:
            return Response(
                {'detail': 'This assessment has no questions yet.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        attempt = AssessmentAttempt.objects.create(
            assessment=assessment,
            user=request.user,
            score=outcome['score'],
            correct_count=outcome['correct_count'],
            total_questions=outcome['total_questions'],
        )

        return Response(
            {
                'attempt': AssessmentAttemptSerializer(attempt).data,
                **outcome,
                'suggestions': build_suggestions(
                    assessment, outcome['score'], outcome['results']
                ),
            },
            status=status.HTTP_201_CREATED,
        )


class MyAttemptsView(viewsets.ReadOnlyModelViewSet):
    """The seeker's assessment history."""

    serializer_class = AssessmentAttemptSerializer
    permission_classes = [IsAuthenticated, IsSeeker]

    def get_queryset(self):
        return AssessmentAttempt.objects.filter(
            user=self.request.user
        ).select_related('assessment')
