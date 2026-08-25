"""
Populate the database with the demo data the interface was designed around.

Run with:  python manage.py seed
The command is safe to run twice; existing records are reused, not duplicated.
"""

import datetime

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import EmployerProfile, Resume, SeekerProfile, User
from applications.models import Application, InterviewFeedback
from jobs.models import Job
from messaging.models import Conversation, Interview, Message, SupportTicket
from notifications.models import Notification
from training.models import Assessment, Choice, Course, Question

DEMO_PASSWORD = 'jobnest123'


class Command(BaseCommand):
    help = 'Create demo users, jobs, courses and applications.'

    @transaction.atomic
    def handle(self, *args, **options):
        admin = self._create_user('admin@jobnest.jo', 'Platform Admin', User.Role.ADMIN)
        admin.is_staff = True
        admin.is_superuser = True
        admin.save(update_fields=['is_staff', 'is_superuser'])

        employers = {
            'CodeLabs': self._create_employer('hiring@codelabs.jo', 'Sami Haddad', 'CodeLabs'),
            'PixelWorks': self._create_employer('hr@pixelworks.jo', 'Nour Khalil', 'PixelWorks'),
            'TechNest': self._create_employer('jobs@technest.jo', 'Omar Nasser', 'TechNest'),
            'FutureTech': self._create_employer('careers@futuretech.jo', 'Dana Salim', 'FutureTech'),
        }

        seekers = [
            self._create_seeker(
                'maryam@example.com',
                'Maryam Abaza',
                job_title='Software Engineering Student',
                skills='React, JavaScript, HTML, CSS, Teamwork',
            ),
            self._create_seeker(
                'layan@example.com',
                'Layan Mosa Saleh',
                job_title='UX Design Student',
                skills='Figma, UX, Design, Prototyping',
            ),
            self._create_seeker(
                'ibrahim@example.com',
                'Ibrahim Ahmad Alhaj Abed',
                job_title='Computer Science Graduate',
                skills='Python, Django, SQL, Problem Solving',
            ),
        ]

        # The three postings the prototype showed, plus one left pending so the
        # moderation queue is not empty during a demo.
        approved_jobs = [
            self._create_job(
                employers['CodeLabs'], admin,
                title='Frontend Developer',
                description=(
                    'Build and maintain React interfaces. Strong JavaScript, HTML and '
                    'CSS skills required, with an eye for clean, accessible design.'
                ),
                location='Remote', salary_min=950, salary_max=950,
            ),
            self._create_job(
                employers['PixelWorks'], admin,
                title='UX Designer',
                description=(
                    'Own the design process end to end: research, wireframes and '
                    'prototyping in Figma for web and mobile products.'
                ),
                location='Amman, Jordan', salary_min=850, salary_max=850,
            ),
            self._create_job(
                employers['TechNest'], admin,
                title='Junior Frontend Developer',
                description=(
                    'A first role for a recent graduate. You will work with React and '
                    'CSS alongside a senior developer who will mentor you.'
                ),
                location='Amman, Jordan', salary_min=600, salary_max=700,
            ),
        ]

        self._create_job(
            employers['FutureTech'], reviewer=None,
            title='Marketing Assistant',
            description=(
                'Responsible for campaigns, reports, and coordinating with the '
                'design team.'
            ),
            location='Amman, Jordan', salary_min=700, salary_max=700,
            status=Job.Status.PENDING,
        )

        # A spread of application states so the progress trail shows all three.
        maryam_junior = self._create_application(
            approved_jobs[2], seekers[0], Application.Status.PENDING
        )
        maryam_frontend = self._create_application(
            approved_jobs[0], seekers[0], Application.Status.ACCEPTED
        )
        layan_ux = self._create_application(
            approved_jobs[1], seekers[1], Application.Status.REJECTED
        )
        ibrahim_frontend = self._create_application(
            approved_jobs[0], seekers[2], Application.Status.PENDING
        )

        self._create_conversations(seekers, employers, approved_jobs)
        self._create_interviews(maryam_frontend, ibrahim_frontend, layan_ux)
        self._create_feedback(layan_ux)
        self._create_support_tickets(seekers)

        self._create_course(
            'UI/UX Design Basics', 'TechUp Academy', 'Online', '4 Weeks',
            datetime.date(2026, 6, 10),
        )
        self._create_course(
            'React for Beginners', 'DevSchool', 'Online', '6 Weeks',
            datetime.date(2026, 6, 20),
        )
        # Courses hosted elsewhere are listed with a link out rather than an
        # in-platform registration.
        self._create_course(
            'Python for Everybody', 'Coursera', 'Online', 'Self-paced',
            datetime.date(2026, 6, 1),
            source=Course.Source.EXTERNAL,
            external_url='https://www.coursera.org/specializations/python',
        )
        self._create_course(
            'The Complete Web Developer Course', 'Udemy', 'Online', 'Self-paced',
            datetime.date(2026, 6, 1),
            source=Course.Source.EXTERNAL,
            external_url='https://www.udemy.com/course/the-complete-web-developer-course-2/',
        )

        self._create_assessments()

        self.stdout.write(self.style.SUCCESS('\nDemo data ready.'))
        self.stdout.write(f'  Password for every demo account: {DEMO_PASSWORD}')
        self.stdout.write('  Admin:    admin@jobnest.jo')
        self.stdout.write('  Employer: hiring@codelabs.jo')
        self.stdout.write('  Seeker:   maryam@example.com')

    # -- helpers ---------------------------------------------------------

    def _create_user(self, email, full_name, role):
        user = User.objects.filter(email=email).first()
        if user is None:
            user = User.objects.create_user(
                email=email, password=DEMO_PASSWORD, full_name=full_name, role=role
            )
            self.stdout.write(f'  + user {email}')
        return user

    def _create_employer(self, email, full_name, company_name):
        user = self._create_user(email, full_name, User.Role.EMPLOYER)
        EmployerProfile.objects.get_or_create(
            user=user,
            defaults={'company_name': company_name, 'company_location': 'Amman, Jordan'},
        )
        return user

    def _create_seeker(self, email, full_name, job_title, skills):
        user = self._create_user(email, full_name, User.Role.SEEKER)
        SeekerProfile.objects.get_or_create(
            user=user, defaults={'location': 'Amman, Jordan'}
        )
        Resume.objects.get_or_create(
            user=user,
            defaults={'full_name': full_name, 'job_title': job_title, 'skills': skills},
        )
        return user

    def _create_job(self, employer, reviewer, *, title, description, location,
                    salary_min, salary_max, status=Job.Status.APPROVED):
        job, created = Job.objects.get_or_create(
            employer=employer,
            title=title,
            defaults={
                'description': description,
                'location': location,
                'salary_min': salary_min,
                'salary_max': salary_max,
                'status': status,
                'reviewed_by': reviewer,
            },
        )
        if created:
            self.stdout.write(f'  + job {title}')
        return job

    def _create_application(self, job, applicant, status):
        application, created = Application.objects.get_or_create(
            job=job,
            applicant=applicant,
            defaults={'status': status, 'cover_letter': 'Please find my details attached.'},
        )
        if created:
            self.stdout.write(f'  + application {applicant.full_name} -> {job.title}')
        return application

    def _create_conversations(self, seekers, employers, jobs):
        """Message threads so the inbox is not empty for either side."""
        threads = [
            (
                seekers[0], employers['CodeLabs'], jobs[0],
                [
                    (seekers[0], 'Hello, is the Frontend Developer role still open?'),
                    (employers['CodeLabs'], 'Yes it is. Are you free for a call on Thursday?'),
                    (seekers[0], 'Thursday works for me. Morning would be ideal.'),
                ],
            ),
            (
                seekers[1], employers['PixelWorks'], jobs[1],
                [
                    (seekers[1], 'Could you tell me more about the design team?'),
                    (employers['PixelWorks'], 'Of course. There are four designers and you would report to the lead.'),
                ],
            ),
            (
                seekers[2], employers['TechNest'], jobs[2],
                [
                    (seekers[2], 'Is the Junior Frontend role open to 2026 graduates?'),
                    (employers['TechNest'], 'It is. We expect to interview in early September.'),
                ],
            ),
        ]

        for seeker, employer, job, messages in threads:
            conversation, created = Conversation.objects.get_or_create(
                seeker=seeker, employer=employer, defaults={'job': job}
            )
            if not created:
                continue

            for sender, body in messages:
                Message.objects.create(
                    conversation=conversation,
                    sender=sender,
                    body=body,
                    # The last message stays unread for whoever did not send it,
                    # so the inbox shows a badge during a demo.
                    is_read=(sender, body) != messages[-1],
                )
            self.stdout.write(
                f'  + conversation {seeker.full_name} and {employer.full_name}'
            )

    @staticmethod
    def _local_time_in(days_ahead, hour):
        """
        A future time at `hour` o'clock in the project's timezone.

        The hour is set on the local time, not on UTC, so an interview seeded
        for 10:00 is shown as 10:00 rather than shifted by the offset.
        """
        local = timezone.localtime(timezone.now()) + datetime.timedelta(days=days_ahead)
        return local.replace(hour=hour, minute=0, second=0, microsecond=0)

    def _create_interviews(self, maryam_frontend, ibrahim_frontend, layan_ux):
        """Two upcoming interviews and one cancelled, so every state is visible."""
        upcoming = [
            (maryam_frontend, 3, 45, 'Bring an example of a React project you built.'),
            (ibrahim_frontend, 6, 30, 'A short technical conversation, no preparation needed.'),
        ]

        for application, days_ahead, minutes, notes in upcoming:
            when = self._local_time_in(days_ahead, hour=10)
            interview, created = Interview.objects.get_or_create(
                application=application,
                defaults={
                    'scheduled_for': when,
                    'duration_minutes': minutes,
                    'notes': notes,
                    'meeting_url': f'https://meet.jit.si/JobNest-Demo-{application.id}',
                },
            )
            if created:
                Notification.objects.create(
                    recipient=application.applicant,
                    kind=Notification.Kind.INTERVIEW,
                    title=f'Interview scheduled for "{application.job.title}"',
                    message=f'{when:%d/%m/%Y %H:%M} - join at {interview.meeting_url}',
                )
                self.stdout.write(
                    f'  + interview {application.applicant.full_name} '
                    f'-> {application.job.title}'
                )

        cancelled_at = self._local_time_in(2, hour=13)
        Interview.objects.get_or_create(
            application=layan_ux,
            defaults={
                'scheduled_for': cancelled_at,
                'duration_minutes': 30,
                'status': Interview.Status.CANCELLED,
                'notes': 'Cancelled: the position was filled internally.',
                'meeting_url': f'https://meet.jit.si/JobNest-Demo-{layan_ux.id}',
            },
        )

    def _create_feedback(self, layan_ux):
        """One piece of interview feedback, so employers have something to read."""
        _, created = InterviewFeedback.objects.get_or_create(
            application=layan_ux,
            defaults={
                'rating': 4,
                'comment': 'Clear process and quick replies, though the wait after the interview was long.',
                'would_recommend': True,
            },
        )
        if created:
            self.stdout.write('  + interview feedback from Layan')

    def _create_support_tickets(self, seekers):
        """One open ticket and one already answered."""
        tickets = [
            (
                seekers[0],
                'Cannot upload my CV',
                SupportTicket.Category.TECHNICAL,
                'The upload button does not respond when I choose a PDF.',
                SupportTicket.Status.OPEN,
                '',
            ),
            (
                seekers[1],
                'How do I change my email address?',
                SupportTicket.Category.ACCOUNT,
                'I would like to use my university email instead.',
                SupportTicket.Status.RESOLVED,
                'Your email is your sign-in name and cannot be changed. '
                'Contact us if you need the account moved.',
            ),
        ]

        for user, subject, category, message, status, reply in tickets:
            _, created = SupportTicket.objects.get_or_create(
                user=user,
                subject=subject,
                defaults={
                    'category': category,
                    'message': message,
                    'status': status,
                    'admin_reply': reply,
                },
            )
            if created:
                self.stdout.write(f'  + support ticket "{subject}"')

    def _create_assessments(self):
        """Two short quizzes, one matching each seeded course's skill area."""
        definitions = [
            {
                'title': 'React Fundamentals',
                'skill_area': 'React',
                'description': 'Five questions on components, state and props.',
                'questions': [
                    (
                        'What does the useState hook return?',
                        [
                            ('A state value and a function to update it', True),
                            ('Only the current state value', False),
                            ('A reference to the DOM node', False),
                            ('A copy of the component props', False),
                        ],
                        'useState returns a pair: the current value and its setter.',
                    ),
                    (
                        'How is data passed from a parent component to a child?',
                        [
                            ('Through props', True),
                            ('Through the browser URL', False),
                            ('By editing the child file directly', False),
                            ('Through localStorage only', False),
                        ],
                        'Props are the standard one-way channel from parent to child.',
                    ),
                    (
                        'What is the purpose of the key prop in a list?',
                        [
                            ('It helps React identify which items changed', True),
                            ('It sets the sort order of the list', False),
                            ('It styles each list item', False),
                            ('It is required for the list to be visible', False),
                        ],
                        'Keys let React match elements between renders.',
                    ),
                    (
                        'When does useEffect run by default?',
                        [
                            ('After every completed render', True),
                            ('Before the first render only', False),
                            ('Only when the page is closed', False),
                            ('Never, unless called manually', False),
                        ],
                        'Without a dependency array it runs after each render.',
                    ),
                    (
                        'Which statement about state is correct?',
                        [
                            ('State should be updated with its setter, not mutated', True),
                            ('State can be changed by direct assignment', False),
                            ('State is shared globally by default', False),
                            ('State cannot hold objects', False),
                        ],
                        'Mutating state directly does not trigger a re-render.',
                    ),
                ],
            },
            {
                'title': 'UI/UX Design Basics',
                'skill_area': 'UI/UX',
                'description': 'Four questions on core interface design principles.',
                'questions': [
                    (
                        'What does "visual hierarchy" mean?',
                        [
                            ('Arranging elements so the most important stands out', True),
                            ('Placing every element at the same size', False),
                            ('Sorting pages alphabetically', False),
                            ('Using only one colour throughout', False),
                        ],
                        'Hierarchy guides the eye to what matters first.',
                    ),
                    (
                        'Why does colour contrast matter?',
                        [
                            ('It keeps text readable, including for low vision', True),
                            ('It makes files smaller', False),
                            ('It speeds up the server', False),
                            ('It is only an aesthetic preference', False),
                        ],
                        'Contrast is an accessibility requirement, not decoration.',
                    ),
                    (
                        'What is a wireframe used for?',
                        [
                            ('Planning layout and structure before visual design', True),
                            ('Writing the database schema', False),
                            ('Testing server performance', False),
                            ('Publishing the finished site', False),
                        ],
                        'Wireframes settle structure before colour and typography.',
                    ),
                    (
                        'What is the main goal of usability testing?',
                        [
                            ('Observing real users to find where they struggle', True),
                            ('Confirming the design looks attractive', False),
                            ('Measuring how much code was written', False),
                            ('Checking the hosting bill', False),
                        ],
                        'It reveals problems the designer cannot see alone.',
                    ),
                ],
            },
        ]

        for spec in definitions:
            assessment, created = Assessment.objects.get_or_create(
                title=spec['title'],
                defaults={
                    'skill_area': spec['skill_area'],
                    'description': spec['description'],
                },
            )
            if not created:
                continue

            self.stdout.write(f'  + assessment {assessment.title}')
            for order, (text, choices, explanation) in enumerate(spec['questions']):
                question = Question.objects.create(
                    assessment=assessment,
                    text=text,
                    order=order,
                    explanation=explanation,
                )
                for choice_text, is_correct in choices:
                    Choice.objects.create(
                        question=question, text=choice_text, is_correct=is_correct
                    )

    def _create_course(self, title, provider, location, duration, start_date,
                       source=Course.Source.JOBNEST, external_url=''):
        course, created = Course.objects.get_or_create(
            title=title,
            provider=provider,
            defaults={
                'location': location,
                'duration': duration,
                'start_date': start_date,
                'source': source,
                'external_url': external_url,
            },
        )
        if created:
            self.stdout.write(f'  + course {title}')
        return course
