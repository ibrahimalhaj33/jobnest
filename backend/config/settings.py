"""
Django settings for the JobNest backend.

Configuration that differs between machines (secret key, debug flag, database,
allowed CORS origins) is read from a `.env` file so the repository never holds
environment-specific values. See `.env.example` for the expected keys.
"""

import sys
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, ['localhost', '127.0.0.1']),
    CORS_ALLOWED_ORIGINS=(list, ['http://localhost:5173']),
    FRONTEND_URL=(str, 'http://localhost:5173'),
)
environ.Env.read_env(BASE_DIR / '.env')

SECRET_KEY = env('SECRET_KEY')
DEBUG = env('DEBUG')
ALLOWED_HOSTS = env('ALLOWED_HOSTS')

# Used to build the password-reset link that is emailed to the user.
FRONTEND_URL = env('FRONTEND_URL')


# --------------------------------------------------------------------------
# Applications
# --------------------------------------------------------------------------

DJANGO_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

THIRD_PARTY_APPS = [
    'rest_framework',
    'rest_framework.authtoken',
    'corsheaders',
]

# Each local app owns one bounded concern of the JobNest domain.
LOCAL_APPS = [
    'accounts',       # identity, profiles and the seeker's resume
    'jobs',           # job postings, moderation and saved jobs
    'applications',   # the seeker <-> employer application transaction
    'training',       # training courses, assessments and registrations
    'messaging',      # direct messages, interviews and support tickets
    'moderation',     # reports of suspicious jobs, employers and messages
    'notifications',  # in-app alerts written by the other apps
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'


# --------------------------------------------------------------------------
# Database
# --------------------------------------------------------------------------
# SQLite by default. Switching to PostgreSQL later only requires changing
# DATABASE_URL in `.env` to e.g. postgres://user:pass@localhost:5432/jobnest.

DATABASES = {
    'default': env.db_url(
        'DATABASE_URL',
        default=f'sqlite:///{BASE_DIR / "db.sqlite3"}',
    )
}


# --------------------------------------------------------------------------
# Authentication
# --------------------------------------------------------------------------

AUTH_USER_MODEL = 'accounts.User'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# The strong default hasher makes the test suite spend most of its time
# hashing fixture passwords. Real runs are unaffected.
if 'test' in sys.argv:
    PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']


# --------------------------------------------------------------------------
# Django REST Framework
# --------------------------------------------------------------------------
# Token authentication: the client sends `Authorization: Token <key>`.
# Chosen over JWT because logging out is a single row delete, which keeps the
# flow simple to reason about and to explain.

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 10,
    'DEFAULT_FILTER_BACKENDS': [
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
}


# --------------------------------------------------------------------------
# CORS
# --------------------------------------------------------------------------
# The Vite dev server runs on a different origin than Django, so the browser
# needs explicit permission to call the API.

CORS_ALLOWED_ORIGINS = env('CORS_ALLOWED_ORIGINS')

# Without this the browser hides Content-Disposition from the page, so the
# resume download cannot read the filename the server chose.
CORS_EXPOSE_HEADERS = ['Content-Disposition']


# --------------------------------------------------------------------------
# Internationalization
# --------------------------------------------------------------------------

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Amman'
USE_I18N = True
USE_TZ = True


# --------------------------------------------------------------------------
# Static and media files
# --------------------------------------------------------------------------

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'


# --------------------------------------------------------------------------
# Email
# --------------------------------------------------------------------------
# By default messages are printed to the terminal, which is enough to
# demonstrate password resets and one-time codes without an SMTP account.
#
# Setting EMAIL_HOST in `.env` switches to real delivery. For Gmail, use
# smtp.gmail.com on port 587 with an App Password, not the account password.

# Lower case on purpose: Django treats upper-case names in this module as
# settings, and rejects the deprecated EMAIL_* settings alongside MAILERS.
_email_host = env('EMAIL_HOST', default='')

if _email_host:
    MAILERS = {
        'default': {
            'BACKEND': 'django.core.mail.backends.smtp.EmailBackend',
            'HOST': _email_host,
            'PORT': env.int('EMAIL_PORT', default=587),
            'USERNAME': env('EMAIL_USER', default=''),
            'PASSWORD': env('EMAIL_PASSWORD', default=''),
            'USE_TLS': env.bool('EMAIL_USE_TLS', default=True),
            'TIMEOUT': 10,
        },
    }
else:
    MAILERS = {
        'default': {
            'BACKEND': 'django.core.mail.backends.console.EmailBackend',
        },
    }

DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL', default='no-reply@jobnest.jo')
