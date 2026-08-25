from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsEmployer, IsSeeker
from jobs.models import Job
from notifications.models import Notification, notify

from .models import Application, InterviewFeedback
from .serializers import (
    ApplicationCreateSerializer,
    ApplicationDecisionSerializer,
    ApplicationSerializer,
    CandidateRatingSerializer,
    InterviewFeedbackSerializer,
)


class ApplyToJobView(APIView):
    """Create the signed-in seeker's application to one job."""

    permission_classes = [IsAuthenticated, IsSeeker]

    def post(self, request, job_id):
        job = get_object_or_404(Job, pk=job_id)

        if job.status != Job.Status.APPROVED:
            return Response(
                {'detail': 'This posting is not open for applications.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = ApplicationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():
                application = serializer.save(job=job, applicant=request.user)
                notify(
                    recipient=job.employer,
                    title=f'New applicant for "{job.title}"',
                    message=f'{request.user.full_name} applied to your posting.',
                    kind=Notification.Kind.NEW_APPLICANT,
                )
        except IntegrityError:
            # Blocked by the unique constraint on (job, applicant).
            return Response(
                {'detail': 'You have already applied to this job.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            ApplicationSerializer(application).data, status=status.HTTP_201_CREATED
        )


class ApplicationViewSet(viewsets.ReadOnlyModelViewSet):
    """The signed-in seeker's own applications, newest first."""

    serializer_class = ApplicationSerializer
    permission_classes = [IsAuthenticated, IsSeeker]

    def get_queryset(self):
        return Application.objects.filter(
            applicant=self.request.user
        ).select_related('job__employer__employer_profile')

    @action(
        detail=True,
        methods=['post'],
        permission_classes=[IsAuthenticated, IsEmployer],
    )
    def decide(self, request, pk=None):
        """
        Accept or reject an application.

        Only the employer who owns the posting may decide, and the applicant is
        notified in the same transaction so a decision is never recorded
        without its notification.
        """
        application = get_object_or_404(
            Application.objects.select_related('job', 'applicant'), pk=pk
        )

        if application.job.employer_id != request.user.id:
            return Response(
                {'detail': 'You can only decide on applications to your own postings.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        if application.is_decided:
            return Response(
                {'detail': 'This application has already been decided.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if application.is_withdrawn:
            return Response(
                {'detail': 'The candidate has withdrawn this application.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = ApplicationDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data['status']
        message = serializer.validated_data.get('message', '')

        with transaction.atomic():
            application.status = new_status
            application.decision_message = message
            application.decided_at = timezone.now()
            application.save(
                update_fields=['status', 'decision_message', 'decided_at']
            )
            notify(
                recipient=application.applicant,
                title=(
                    f'Your application for "{application.job.title}" was '
                    f'{"accepted" if new_status == Application.Status.ACCEPTED else "rejected"}'
                ),
                message=message,
                kind=Notification.Kind.APPLICATION_UPDATE,
            )

        return Response(ApplicationSerializer(application).data)

    @action(detail=True, methods=['post'])
    def withdraw(self, request, pk=None):
        """
        Withdraw an application before the employer has decided on it.

        The record is kept rather than deleted, so the employer sees that the
        candidate stepped back rather than the application silently vanishing.
        """
        application = get_object_or_404(
            Application.objects.select_related('job', 'applicant'),
            pk=pk,
            applicant=request.user,
        )

        if application.is_decided:
            return Response(
                {'detail': 'This application has already been decided and cannot be withdrawn.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if application.is_withdrawn:
            return Response(
                {'detail': 'You have already withdrawn this application.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            application.status = Application.Status.WITHDRAWN
            application.withdrawn_at = timezone.now()
            application.save(update_fields=['status', 'withdrawn_at'])

            notify(
                recipient=application.job.employer,
                title=f'{request.user.full_name} withdrew their application',
                message=f'For "{application.job.title}".',
                kind=Notification.Kind.APPLICATION_UPDATE,
            )

        return Response(ApplicationSerializer(application).data)

    @action(
        detail=True,
        methods=['post'],
        permission_classes=[IsAuthenticated, IsEmployer],
    )
    def rate(self, request, pk=None):
        """Record the employer's private rating of a candidate."""
        application = get_object_or_404(
            Application.objects.select_related('job'), pk=pk
        )
        if application.job.employer_id != request.user.id:
            return Response(
                {'detail': 'You can only rate applicants to your own postings.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = CandidateRatingSerializer(
            application, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    @action(
        detail=True,
        methods=['post'],
        url_path='feedback',
        permission_classes=[IsAuthenticated, IsSeeker],
    )
    def leave_feedback(self, request, pk=None):
        """The applicant rates how the interview process went."""
        application = get_object_or_404(
            Application.objects.select_related('job'), pk=pk, applicant=request.user
        )

        if not application.is_decided:
            return Response(
                {'detail': 'You can leave feedback once a decision has been made.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if hasattr(application, 'interview_feedback'):
            return Response(
                {'detail': 'You have already left feedback for this application.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = InterviewFeedbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        feedback = serializer.save(application=application)

        notify(
            recipient=application.job.employer,
            title=f'Interview feedback for "{application.job.title}"',
            message=f'{feedback.rating}/5 from an applicant.',
            kind=Notification.Kind.APPLICATION_UPDATE,
        )
        return Response(
            InterviewFeedbackSerializer(feedback).data, status=status.HTTP_201_CREATED
        )


class InterviewFeedbackViewSet(viewsets.ReadOnlyModelViewSet):
    """Feedback an employer has received across their postings."""

    serializer_class = InterviewFeedbackSerializer
    permission_classes = [IsAuthenticated, IsEmployer]

    def get_queryset(self):
        return InterviewFeedback.objects.filter(
            application__job__employer=self.request.user
        ).select_related('application__job')
