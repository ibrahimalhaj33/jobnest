"""Root URL configuration for the JobNest API."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from accounts.views import (
    ChangePasswordView,
    EmployerProfileView,
    GitHubImportView,
    LoginVerifyView,
    LoginView,
    LogoutView,
    MeView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    PublicCompanyView,
    RegisterView,
    ResumePdfView,
    ResumeTemplatesView,
    ResumeView,
    SeekerProfileView,
    TwoFactorConfirmView,
    TwoFactorDisableView,
    TwoFactorEnableView,
)
from applications.views import (
    ApplicationViewSet,
    ApplyToJobView,
    InterviewFeedbackViewSet,
)
from messaging.views import (
    ConversationViewSet,
    InterviewViewSet,
    SupportTicketViewSet,
)
from moderation.views import ReportViewSet
from jobs.views import JobViewSet, SavedJobViewSet
from notifications.views import NotificationViewSet
from training.views import (
    AssessmentViewSet,
    CourseViewSet,
    MyAttemptsView,
    MyRegistrationsView,
)

router = DefaultRouter()
router.register('jobs', JobViewSet, basename='job')
router.register('saved-jobs', SavedJobViewSet, basename='saved-job')
router.register('applications', ApplicationViewSet, basename='application')
router.register('courses', CourseViewSet, basename='course')
router.register('my-registrations', MyRegistrationsView, basename='my-registration')
router.register('assessments', AssessmentViewSet, basename='assessment')
router.register('my-attempts', MyAttemptsView, basename='my-attempt')
router.register('notifications', NotificationViewSet, basename='notification')
router.register('conversations', ConversationViewSet, basename='conversation')
router.register('interviews', InterviewViewSet, basename='interview')
router.register('support-tickets', SupportTicketViewSet, basename='support-ticket')
router.register('reports', ReportViewSet, basename='report')
router.register(
    'received-feedback', InterviewFeedbackViewSet, basename='received-feedback'
)

auth_patterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('login/verify/', LoginVerifyView.as_view(), name='login-verify'),
    path('2fa/enable/', TwoFactorEnableView.as_view(), name='2fa-enable'),
    path('2fa/confirm/', TwoFactorConfirmView.as_view(), name='2fa-confirm'),
    path('2fa/disable/', TwoFactorDisableView.as_view(), name='2fa-disable'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('me/', MeView.as_view(), name='me'),
    path('change-password/', ChangePasswordView.as_view(), name='change-password'),
    path('password-reset/', PasswordResetRequestView.as_view(), name='password-reset'),
    path(
        'password-reset/confirm/',
        PasswordResetConfirmView.as_view(),
        name='password-reset-confirm',
    ),
]

api_patterns = [
    path('auth/', include(auth_patterns)),
    path('profile/seeker/', SeekerProfileView.as_view(), name='seeker-profile'),
    path('profile/employer/', EmployerProfileView.as_view(), name='employer-profile'),
    path('resume/', ResumeView.as_view(), name='resume'),
    path('resume/pdf/', ResumePdfView.as_view(), name='resume-pdf'),
    path('resume/templates/', ResumeTemplatesView.as_view(), name='resume-templates'),
    path('profile/import/github/', GitHubImportView.as_view(), name='github-import'),
    path(
        'companies/<int:employer_id>/',
        PublicCompanyView.as_view(),
        name='public-company',
    ),
    path('jobs/<int:job_id>/apply/', ApplyToJobView.as_view(), name='job-apply'),
    path('', include(router.urls)),
]

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(api_patterns)),
    # Browsable-API login, useful while testing endpoints by hand.
    path('api-auth/', include('rest_framework.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
