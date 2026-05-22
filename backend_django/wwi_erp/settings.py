"""
Django settings for wwi_erp project.
"""

from pathlib import Path
import os

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'django-insecure-dev-key-change-in-production'

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = ['*']

# Django 4+ CSRF: include scheme + host + port for non-default ports (e.g. SLURP2 test :18080).
CSRF_TRUSTED_ORIGINS = [
    'http://127.0.0.1:8000',
    'http://localhost:8000',
]
CSRF_TRUSTED_ORIGINS.extend(
    origin.strip()
    for origin in os.environ.get('CSRF_TRUSTED_ORIGINS', '').split(',')
    if origin.strip()
)

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'erp_core.apps.ErpCoreConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'wwi_erp.urls'

# Django web UI (templates + HTMX)
LOGIN_URL = '/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/login/'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'erp_core.context_processors.slurp_web',
            ],
        },
    },
]

WSGI_APPLICATION = 'wwi_erp.wsgi.application'

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR.parent / 'wwi_erp.db',
    }
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization
LANGUAGE_CODE = 'en-us'
# US Central with real DST (spring forward / fall back). IANA id — not a fixed UTC offset.
# Winter: CST (UTC-6). Summer: CDT (UTC-5).
BUSINESS_TIME_ZONE = 'America/Chicago'
TIME_ZONE = BUSINESS_TIME_ZONE
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Media files (user uploads)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# REST Framework
REST_FRAMEWORK = {
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 100
}

# HTML→PDF (xhtml2pdf): in-process is much faster on Windows (no subprocess spawn per PDF).
# Set env HTML_PDF_USE_SUBPROCESS=1 if a template hangs the worker and you need a killable child process.
HTML_PDF_USE_SUBPROCESS = os.environ.get('HTML_PDF_USE_SUBPROCESS', '').lower() in ('1', 'true', 'yes')

# Address autocomplete (vendor facility address): Mapbox Geocoding API is used when set; otherwise OSM Nominatim.
# https://account.mapbox.com/ — create a token with Geocoding scope; keep server-side only.
MAPBOX_ACCESS_TOKEN = (os.environ.get('MAPBOX_ACCESS_TOKEN') or '').strip()

# Email configuration (GoDaddy Microsoft 365)
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.office365.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'customerservice@wildwoodingredients.com'
EMAIL_HOST_PASSWORD = 'dR2501$Dr'
DEFAULT_FROM_EMAIL = 'customerservice@wildwoodingredients.com'
EMAIL_REPLY_TO = 'customerservice@wildwoodingredients.com'

# Base URL for links in email (password reset). Defaults to local Django.
SITE_URL = os.environ.get('SITE_URL', 'http://127.0.0.1:8000')