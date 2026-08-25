from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import EmployerProfile, User
from notifications.models import Notification

from .models import Conversation, Message, SupportTicket


def make_user(email, role, full_name='Test User'):
    return User.objects.create_user(
        email=email, password='strong-pass-123', full_name=full_name, role=role
    )


class SupportTicketTests(APITestCase):
    """Where a support request goes, and who is allowed to see it."""

    def setUp(self):
        self.seeker = make_user('seeker@example.com', User.Role.SEEKER, 'Maryam Abaza')
        self.other = make_user('other@example.com', User.Role.SEEKER, 'Layan')
        self.admin = make_user('admin@example.com', User.Role.ADMIN, 'Platform Admin')
        self.payload = {
            'subject': 'Cannot upload my CV',
            'category': 'TECHNICAL',
            'message': 'The upload button does not respond.',
        }

    def test_raising_a_ticket_notifies_every_administrator(self):
        second_admin = make_user('admin2@example.com', User.Role.ADMIN)
        self.client.force_authenticate(self.seeker)
        response = self.client.post(reverse('support-ticket-list'), self.payload)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], 'OPEN')
        for admin in (self.admin, second_admin):
            self.assertEqual(
                admin.notifications.filter(kind=Notification.Kind.SUPPORT).count(), 1
            )

    def test_a_user_sees_only_their_own_tickets(self):
        SupportTicket.objects.create(user=self.seeker, subject='Mine', message='x')
        SupportTicket.objects.create(user=self.other, subject='Theirs', message='y')

        self.client.force_authenticate(self.seeker)
        response = self.client.get(reverse('support-ticket-list'))
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['subject'], 'Mine')

    def test_an_administrator_sees_the_whole_queue(self):
        SupportTicket.objects.create(user=self.seeker, subject='Mine', message='x')
        SupportTicket.objects.create(user=self.other, subject='Theirs', message='y')

        self.client.force_authenticate(self.admin)
        response = self.client.get(reverse('support-ticket-list'))
        self.assertEqual(response.data['count'], 2)
        # The sender is identified so the queue can be answered.
        self.assertIn('from_email', response.data['results'][0])

    def test_administrator_reply_resolves_and_notifies_the_sender(self):
        ticket = SupportTicket.objects.create(
            user=self.seeker, subject='Cannot upload my CV', message='x'
        )
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse('support-ticket-respond', args=[ticket.id]),
            {'admin_reply': 'Try a PDF under 5MB.', 'resolve': True},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, SupportTicket.Status.RESOLVED)
        self.assertEqual(ticket.admin_reply, 'Try a PDF under 5MB.')

        notification = self.seeker.notifications.get(kind=Notification.Kind.SUPPORT)
        self.assertIn('Cannot upload my CV', notification.title)

    def test_a_reply_can_leave_the_ticket_open(self):
        ticket = SupportTicket.objects.create(
            user=self.seeker, subject='Question', message='x'
        )
        self.client.force_authenticate(self.admin)
        self.client.post(
            reverse('support-ticket-respond', args=[ticket.id]),
            {'admin_reply': 'Looking into it.', 'resolve': False},
        )
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, SupportTicket.Status.OPEN)

    def test_an_ordinary_user_cannot_reply_to_a_ticket(self):
        ticket = SupportTicket.objects.create(
            user=self.seeker, subject='Mine', message='x'
        )
        self.client.force_authenticate(self.seeker)
        response = self.client.post(
            reverse('support-ticket-respond', args=[ticket.id]),
            {'admin_reply': 'Resolved by me.'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_support_requires_authentication(self):
        self.assertEqual(
            self.client.get(reverse('support-ticket-list')).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )


class ConversationTests(APITestCase):
    def setUp(self):
        self.seeker = make_user('seeker@example.com', User.Role.SEEKER, 'Maryam')
        self.employer = make_user('employer@example.com', User.Role.EMPLOYER, 'Sami')
        EmployerProfile.objects.create(user=self.employer, company_name='CodeLabs')
        self.outsider = make_user('nosy@example.com', User.Role.SEEKER, 'Nosy')

    def start(self, sender, recipient, body='Hello'):
        self.client.force_authenticate(sender)
        return self.client.post(
            reverse('conversation-start'),
            {'recipient_id': recipient.id, 'body': body},
        )

    def test_a_seeker_can_open_a_thread_with_an_employer(self):
        response = self.start(self.seeker, self.employer, 'Is the role still open?')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['other_name'], 'Sami')
        self.assertEqual(self.employer.notifications.count(), 1)

    def test_the_same_pair_reuses_one_thread(self):
        self.start(self.seeker, self.employer, 'First')
        self.start(self.seeker, self.employer, 'Second')
        self.assertEqual(Conversation.objects.count(), 1)
        self.assertEqual(Message.objects.count(), 2)

    def test_two_seekers_cannot_message_each_other(self):
        response = self.start(self.seeker, self.outsider)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_an_outsider_cannot_read_a_thread(self):
        self.start(self.seeker, self.employer)
        conversation = Conversation.objects.get()

        self.client.force_authenticate(self.outsider)
        response = self.client.get(
            reverse('conversation-messages', args=[conversation.id])
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_reading_a_thread_marks_the_other_side_as_read(self):
        self.start(self.seeker, self.employer, 'Hello')
        conversation = Conversation.objects.get()

        self.client.force_authenticate(self.employer)
        self.assertEqual(
            self.client.get(reverse('conversation-unread-count')).data['unread'], 1
        )
        self.client.get(reverse('conversation-messages', args=[conversation.id]))
        self.assertEqual(
            self.client.get(reverse('conversation-unread-count')).data['unread'], 0
        )

    def test_your_own_messages_never_count_as_unread(self):
        self.start(self.seeker, self.employer, 'Hello')
        self.client.force_authenticate(self.seeker)
        self.assertEqual(
            self.client.get(reverse('conversation-unread-count')).data['unread'], 0
        )
