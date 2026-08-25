import uuid

from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import User
from accounts.permissions import IsAdminRole, IsEmployer
from applications.models import Application
from notifications.models import Notification, notify

from .models import Conversation, Interview, Message, SupportTicket
from .serializers import (
    ConversationSerializer,
    InterviewSerializer,
    MessageSerializer,
    ScheduleInterviewSerializer,
    StartConversationSerializer,
    SupportReplySerializer,
    SupportTicketSerializer,
)


class ConversationViewSet(viewsets.ReadOnlyModelViewSet):
    """Private threads the signed-in user takes part in."""

    serializer_class = ConversationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        return (
            Conversation.objects.filter(Q(seeker=user) | Q(employer=user))
            .select_related('seeker', 'employer', 'job')
            .prefetch_related('messages')
        )

    @action(detail=True, methods=['get'])
    def messages(self, request, pk=None):
        """Read a thread, marking the other side's messages as read."""
        conversation = self.get_object()
        queryset = conversation.messages.select_related('sender')

        conversation.messages.filter(is_read=False).exclude(
            sender=request.user
        ).update(is_read=True)

        return Response(
            MessageSerializer(queryset, many=True, context={'request': request}).data
        )

    @action(detail=True, methods=['post'], url_path='send')
    def send_message(self, request, pk=None):
        conversation = self.get_object()

        serializer = MessageSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            message = serializer.save(conversation=conversation, sender=request.user)
            # Touch the thread so the inbox orders by latest activity.
            conversation.save(update_fields=['updated_at'])
            notify(
                recipient=conversation.other_participant(request.user),
                title=f'New message from {request.user.full_name}',
                message=message.body[:120],
                kind=Notification.Kind.MESSAGE,
            )

        return Response(
            MessageSerializer(message, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=['post'])
    def start(self, request):
        """
        Open a thread with another user, reusing the existing one if there is
        already a conversation between the pair.
        """
        serializer = StartConversationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        other = get_object_or_404(User, pk=data['recipient_id'], is_active=True)

        # A thread always has one seeker and one employer.
        if request.user.is_seeker and other.is_employer:
            seeker, employer = request.user, other
        elif request.user.is_employer and other.is_seeker:
            seeker, employer = other, request.user
        else:
            return Response(
                {'detail': 'Messages are between a job seeker and an employer.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            conversation, _ = Conversation.objects.get_or_create(
                seeker=seeker,
                employer=employer,
                defaults={'job_id': data.get('job_id')},
            )
            message = Message.objects.create(
                conversation=conversation, sender=request.user, body=data['body']
            )
            notify(
                recipient=other,
                title=f'New message from {request.user.full_name}',
                message=message.body[:120],
                kind=Notification.Kind.MESSAGE,
            )

        return Response(
            ConversationSerializer(conversation, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=['get'], url_path='unread-count')
    def unread_count(self, request):
        total = (
            Message.objects.filter(
                Q(conversation__seeker=request.user)
                | Q(conversation__employer=request.user),
                is_read=False,
            )
            .exclude(sender=request.user)
            .count()
        )
        return Response({'unread': total})

    def get_object(self):
        conversation = get_object_or_404(
            Conversation.objects.select_related('seeker', 'employer', 'job'),
            pk=self.kwargs['pk'],
        )
        if not conversation.includes(self.request.user):
            self.permission_denied(self.request, message='This is not your conversation.')
        return conversation


class InterviewViewSet(viewsets.ReadOnlyModelViewSet):
    """Interviews the signed-in user is either running or attending."""

    serializer_class = InterviewSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        base = Interview.objects.select_related(
            'application__applicant', 'application__job'
        )
        if user.is_employer:
            return base.filter(application__job__employer=user)
        return base.filter(application__applicant=user)

    @action(
        detail=False,
        methods=['post'],
        permission_classes=[IsAuthenticated, IsEmployer],
    )
    def schedule(self, request):
        serializer = ScheduleInterviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        application = get_object_or_404(
            Application.objects.select_related('job', 'applicant'),
            pk=data['application_id'],
        )
        if application.job.employer_id != request.user.id:
            return Response(
                {'detail': 'You can only interview applicants to your own postings.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        # A Jitsi room needs no account or API key, so the link works for both
        # sides straight away.
        room = f'JobNest-{application.id}-{uuid.uuid4().hex[:8]}'
        meeting_url = f'https://meet.jit.si/{room}'

        with transaction.atomic():
            interview = Interview.objects.create(
                application=application,
                scheduled_for=data['scheduled_for'],
                duration_minutes=data.get('duration_minutes', 30),
                notes=data.get('notes', ''),
                meeting_url=meeting_url,
            )
            # Move the application on, so the trail reflects the invitation.
            if application.status == Application.Status.PENDING:
                application.status = Application.Status.REVIEWED
                application.save(update_fields=['status'])

            notify(
                recipient=application.applicant,
                title=f'Interview scheduled for "{application.job.title}"',
                message=(
                    f'{data["scheduled_for"]:%d/%m/%Y %H:%M} — join at {meeting_url}'
                ),
                kind=Notification.Kind.INTERVIEW,
            )

        return Response(
            InterviewSerializer(interview).data, status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        interview = self.get_object()
        if interview.application.job.employer_id != request.user.id:
            return Response(
                {'detail': 'Only the employer can cancel an interview.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        interview.status = Interview.Status.CANCELLED
        interview.save(update_fields=['status'])
        notify(
            recipient=interview.application.applicant,
            title=f'Interview for "{interview.application.job.title}" was cancelled',
            kind=Notification.Kind.INTERVIEW,
        )
        return Response(InterviewSerializer(interview).data)


class SupportTicketViewSet(viewsets.ModelViewSet):
    """
    Support requests.

    Everyone sees the tickets they raised. Administrators see the whole queue,
    because answering it is their job.
    """

    serializer_class = SupportTicketSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post']

    def get_queryset(self):
        queryset = SupportTicket.objects.select_related('user')
        if self.request.user.is_admin_role or self.request.user.is_superuser:
            return queryset
        return queryset.filter(user=self.request.user)

    def perform_create(self, serializer):
        ticket = serializer.save(user=self.request.user)
        # Let the administrators know something is waiting.
        for admin in User.objects.filter(role=User.Role.ADMIN, is_active=True):
            notify(
                recipient=admin,
                title=f'New support ticket: {ticket.subject}',
                message=ticket.message[:120],
                kind=Notification.Kind.SUPPORT,
            )

    @action(
        detail=True,
        methods=['post'],
        permission_classes=[IsAuthenticated, IsAdminRole],
    )
    def respond(self, request, pk=None):
        """Answer a ticket and, by default, close it."""
        ticket = get_object_or_404(
            SupportTicket.objects.select_related('user'), pk=pk
        )

        serializer = SupportReplySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reply = serializer.validated_data['admin_reply']

        with transaction.atomic():
            ticket.admin_reply = reply
            if serializer.validated_data['resolve']:
                ticket.status = SupportTicket.Status.RESOLVED
            ticket.save(update_fields=['admin_reply', 'status'])

            notify(
                recipient=ticket.user,
                title=f'Support replied about "{ticket.subject}"',
                message=reply[:150],
                kind=Notification.Kind.SUPPORT,
            )

        return Response(SupportTicketSerializer(ticket).data)
