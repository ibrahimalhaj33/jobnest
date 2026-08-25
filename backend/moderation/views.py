from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import User
from accounts.permissions import IsAdminRole
from jobs.models import Job
from notifications.models import Notification, notify

from .models import Report
from .serializers import ReportSerializer, ReviewReportSerializer


def _describe(kind, target_id):
    """A readable label for the reported item, captured at reporting time."""
    if kind == Report.Kind.JOB:
        job = Job.objects.filter(pk=target_id).select_related(
            'employer__employer_profile'
        ).first()
        return f'{job.title} at {job.company}' if job else f'Job #{target_id}'

    if kind == Report.Kind.EMPLOYER:
        employer = User.objects.filter(pk=target_id).first()
        if employer is None:
            return f'Employer #{target_id}'
        profile = getattr(employer, 'employer_profile', None)
        return profile.company_name if profile else employer.full_name

    return f'Message #{target_id}'


class ReportViewSet(viewsets.ModelViewSet):
    """
    Reports of suspicious content.

    People see the reports they filed. Administrators see all of them and
    decide what to do.
    """

    serializer_class = ReportSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post']

    def get_queryset(self):
        queryset = Report.objects.select_related('reporter')
        if self.request.user.is_admin_role or self.request.user.is_superuser:
            return queryset
        return queryset.filter(reporter=self.request.user)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        kind = serializer.validated_data['kind']
        target_id = serializer.validated_data['target_id']

        try:
            with transaction.atomic():
                report = serializer.save(
                    reporter=request.user,
                    target_label=_describe(kind, target_id),
                )
                for admin in User.objects.filter(
                    role=User.Role.ADMIN, is_active=True
                ):
                    notify(
                        recipient=admin,
                        title=f'Content reported: {report.target_label}',
                        message=f'{report.get_reason_display()} — {report.details[:100]}',
                        kind=Notification.Kind.SUPPORT,
                    )
        except IntegrityError:
            return Response(
                {'detail': 'You have already reported this.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            ReportSerializer(report).data, status=status.HTTP_201_CREATED
        )

    @action(
        detail=True,
        methods=['post'],
        permission_classes=[IsAuthenticated, IsAdminRole],
    )
    def review(self, request, pk=None):
        """Close a report, optionally taking the reported job down."""
        report = get_object_or_404(Report, pk=pk)

        serializer = ReviewReportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        with transaction.atomic():
            report.status = data['status']
            report.admin_note = data.get('admin_note', '')
            report.reviewed_by = request.user
            report.save(update_fields=['status', 'admin_note', 'reviewed_by'])

            if data['unpublish_job'] and report.kind == Report.Kind.JOB:
                job = Job.objects.filter(pk=report.target_id).first()
                if job and job.status == Job.Status.APPROVED:
                    job.status = Job.Status.REJECTED
                    job.review_note = f'Removed after a report: {report.admin_note}'
                    job.reviewed_by = request.user
                    job.save(
                        update_fields=['status', 'review_note', 'reviewed_by', 'updated_at']
                    )
                    notify(
                        recipient=job.employer,
                        title=f'Your posting "{job.title}" was removed',
                        message=report.admin_note,
                        kind=Notification.Kind.JOB_REVIEWED,
                    )

            notify(
                recipient=report.reporter,
                title=f'Your report about "{report.target_label}" was reviewed',
                message=report.admin_note,
                kind=Notification.Kind.SUPPORT,
            )

        return Response(ReportSerializer(report).data)
