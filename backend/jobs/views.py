from django.db.models import Count
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import Resume
from accounts.permissions import IsAdminRole, IsEmployer, IsSeeker
from notifications.models import Notification, notify
from notifications.services import alert_seekers_about_job

from .models import Job, SavedJob
from .permissions import IsJobOwner
from .serializers import JobReviewSerializer, JobSerializer, SavedJobSerializer
from .services import rank_by_match


class JobViewSet(viewsets.ModelViewSet):
    """
    Job postings.

    The default listing only exposes approved jobs. Employers reach their own
    postings through `mine`, and administrators reach the moderation queue
    through `pending`.
    """

    serializer_class = JobSerializer
    permission_classes = [IsAuthenticated]
    search_fields = [
        'title',
        'description',
        'location',
        'employer__employer_profile__company_name',
    ]
    ordering_fields = ['created_at', 'salary_min', 'title']

    def get_queryset(self):
        return (
            Job.objects.filter(status=Job.Status.APPROVED)
            .select_related('employer__employer_profile')
        )

    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsEmployer()]
        if self.action in {'update', 'partial_update', 'destroy'}:
            return [IsAuthenticated(), IsEmployer(), IsJobOwner()]
        if self.action in {'pending', 'approve', 'reject'}:
            return [IsAuthenticated(), IsAdminRole()]
        if self.action in {'mine', 'applications'}:
            return [IsAuthenticated(), IsEmployer()]
        if self.action == 'stats':
            # Employers see their own numbers, administrators see the platform.
            return [IsAuthenticated(), (IsEmployer | IsAdminRole)()]
        if self.action == 'recommended':
            return [IsAuthenticated(), IsSeeker()]
        return super().get_permissions()

    def get_object(self):
        # Owners and administrators need to reach postings that are not yet
        # approved, so object lookups search every posting and rely on the
        # object-level permission to restrict access.
        queryset = Job.objects.select_related('employer__employer_profile')
        obj = get_object_or_404(queryset, pk=self.kwargs['pk'])
        self.check_object_permissions(self.request, obj)
        return obj

    def perform_create(self, serializer):
        # A new posting is always unpublished until an administrator reviews it.
        serializer.save(employer=self.request.user, status=Job.Status.PENDING)

    @action(detail=False, methods=['get'])
    def recommended(self, request):
        """Approved jobs ordered by how well they match the seeker's resume."""
        resume = Resume.objects.filter(user=request.user).first()
        jobs = rank_by_match(list(self.get_queryset()), resume)

        page = self.paginate_queryset(jobs)
        serializer = self.get_serializer(page if page is not None else jobs, many=True)
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def mine(self, request):
        """Every posting created by the signed-in employer, whatever its status."""
        # Ordering is explicit because an aggregate query does not inherit the
        # model's default ordering.
        jobs = (
            Job.objects.filter(employer=request.user)
            .select_related('employer__employer_profile')
            .annotate(application_count=Count('applications'))
            .order_by('-created_at')
        )
        page = self.paginate_queryset(jobs)
        serializer = self.get_serializer(page if page is not None else jobs, many=True)
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """
        Counts for the employer's dashboard, or platform-wide totals for an
        administrator.
        """
        from applications.models import Application

        if request.user.is_employer:
            jobs = Job.objects.filter(employer=request.user)
            applications = Application.objects.filter(job__employer=request.user)
            by_status = {
                row['status']: row['total']
                for row in applications.values('status').annotate(total=Count('id'))
            }
            top = list(
                jobs.annotate(total=Count('applications'))
                .order_by('-total')[:5]
                .values('id', 'title', 'status', 'total')
            )
            return Response(
                {
                    'scope': 'employer',
                    'jobs_total': jobs.count(),
                    'jobs_approved': jobs.filter(status=Job.Status.APPROVED).count(),
                    'jobs_pending': jobs.filter(status=Job.Status.PENDING).count(),
                    'jobs_rejected': jobs.filter(status=Job.Status.REJECTED).count(),
                    'applications_total': applications.count(),
                    'applications_pending': by_status.get('PENDING', 0),
                    'applications_accepted': by_status.get('ACCEPTED', 0),
                    'applications_rejected': by_status.get('REJECTED', 0),
                    'top_jobs': top,
                }
            )

        # Administrators see the whole platform.
        from accounts.models import User
        from training.models import Course, CourseRegistration

        return Response(
            {
                'scope': 'admin',
                'users_total': User.objects.filter(is_active=True).count(),
                'seekers': User.objects.filter(role=User.Role.SEEKER, is_active=True).count(),
                'employers': User.objects.filter(role=User.Role.EMPLOYER, is_active=True).count(),
                'jobs_total': Job.objects.count(),
                'jobs_approved': Job.objects.filter(status=Job.Status.APPROVED).count(),
                'jobs_pending': Job.objects.filter(status=Job.Status.PENDING).count(),
                'jobs_rejected': Job.objects.filter(status=Job.Status.REJECTED).count(),
                'applications_total': Application.objects.count(),
                'courses_total': Course.objects.filter(is_active=True).count(),
                'course_registrations': CourseRegistration.objects.count(),
                'top_jobs': list(
                    Job.objects.annotate(total=Count('applications'))
                    .order_by('-total')[:5]
                    .values('id', 'title', 'status', 'total')
                ),
            }
        )

    @action(detail=False, methods=['get'])
    def pending(self, request):
        """The administrator's moderation queue."""
        jobs = (
            Job.objects.filter(status=Job.Status.PENDING)
            .select_related('employer__employer_profile')
        )
        page = self.paginate_queryset(jobs)
        serializer = self.get_serializer(page if page is not None else jobs, many=True)
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        return self._review(request, Job.Status.APPROVED)

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        return self._review(request, Job.Status.REJECTED)

    def _review(self, request, new_status):
        job = self.get_object()
        if job.status != Job.Status.PENDING:
            return Response(
                {'detail': 'This posting has already been reviewed.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = JobReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        job.status = new_status
        job.reviewed_by = request.user
        job.review_note = serializer.validated_data.get('review_note', '')
        job.save(update_fields=['status', 'reviewed_by', 'review_note', 'updated_at'])

        was_approved = new_status == Job.Status.APPROVED
        notify(
            recipient=job.employer,
            title=f'Your posting "{job.title}" was {"approved" if was_approved else "rejected"}',
            message=job.review_note,
            kind=Notification.Kind.JOB_REVIEWED,
        )

        # Alert interested seekers the moment the posting becomes visible.
        alerted = alert_seekers_about_job(job) if was_approved else 0

        data = JobSerializer(job).data
        data['seekers_alerted'] = alerted
        return Response(data)

    @action(detail=True, methods=['get'])
    def applications(self, request, pk=None):
        """The applications received by one of the employer's own postings."""
        from applications.serializers import ApplicationForEmployerSerializer

        job = self.get_object()
        if job.employer_id != request.user.id:
            return Response(
                {'detail': 'You can only review applications to your own postings.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        queryset = job.applications.select_related('applicant')
        page = self.paginate_queryset(queryset)
        serializer = ApplicationForEmployerSerializer(
            page if page is not None else queryset, many=True
        )
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)


class SavedJobViewSet(viewsets.ModelViewSet):
    """Bookmarked jobs, scoped to the signed-in seeker."""

    serializer_class = SavedJobSerializer
    permission_classes = [IsAuthenticated, IsSeeker]
    http_method_names = ['get', 'post', 'delete']

    def get_queryset(self):
        return SavedJob.objects.filter(user=self.request.user).select_related(
            'job__employer__employer_profile'
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
