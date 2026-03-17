"""
Django settings for config project.
"""

import os
from pathlib import Path
from decouple import config

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# ==================== SECURITY WARNING: SECRET KEY ====================
# Keep this secret in production. Use environment variable.
SECRET_KEY = config('SECRET_KEY')

# ==================== SECURITY WARNING: DEBUG ====================
DEBUG = False  # CRITICAL: Must be False in production

ALLOWED_HOSTS = [
    'finance.umojawetu.com',
    'www.finance.umojawetu.com',
    'umojawetu.pythonanywhere.com',  # Replace with your actual PythonAnywhere username
]

# ==================== APPLICATION DEFINITION ====================
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    
    # Third-party apps
    'phonenumber_field',
    'crispy_forms',
    'crispy_bootstrap5',
    
    # Security apps
    'axes',
    'csp',
    
    # Local apps
    'accounts',
    'core',
    'payments',
    'public',
    'community_events',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'csp.middleware.CSPMiddleware',
    'axes.middleware.AxesMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# ==================== DATABASE ====================
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# ==================== AUTHENTICATION ====================
AUTH_USER_MODEL = 'accounts.User'

AUTHENTICATION_BACKENDS = [
    'axes.backends.AxesStandaloneBackend',
    'django.contrib.auth.backends.ModelBackend',
]

# ==================== PASSWORD VALIDATION ====================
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

# ==================== INTERNATIONALIZATION ====================
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# ==================== STATIC & MEDIA FILES ====================
STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# ==================== DEFAULT PRIMARY KEY ====================
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ==================== CRISPY FORMS ====================
CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

# ==================== LOGIN/LOGOUT URLS ====================
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'dashboard'
LOGOUT_REDIRECT_URL = 'home'

# ==================== PHONE NUMBER SETTINGS ====================
PHONENUMBER_DEFAULT_REGION = "GB"
PHONENUMBER_DB_FORMAT = "E164"

# ==================== EMAIL CONFIGURATION ====================
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.office365.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = config('FinanceApp@umojawetu.com', default='')
EMAIL_HOST_PASSWORD = config('whxxpqzjlnttqtvt', default='')
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='Umoja Wetu <FinanceApp@umojawetu.com>')

# ==================== SITE URL ====================
SITE_URL = config('SITE_URL', default='http://127.0.0.1:8000')

# ==================== EMAIL SUBJECTS ====================
REQUEST_SUBMITTED_SUBJECT = 'Umoja Wetu: Request Submitted Successfully'
REQUEST_APPROVED_SUBJECT = 'Umoja Wetu: Request Approved'
REQUEST_REJECTED_SUBJECT = 'Umoja Wetu: Request Update'
APPROVER_NOTIFICATION_SUBJECT = 'Umoja Wetu: Action Required - Pending Approval'

# ==================== STRIPE PAYMENT ====================
STRIPE_PUBLISHABLE_KEY = config('STRIPE_PUBLISHABLE_KEY')
STRIPE_SECRET_KEY = config('STRIPE_SECRET_KEY')
STRIPE_WEBHOOK_SECRET = config('STRIPE_WEBHOOK_SECRET', default='')

# ==================== CURRENCY ====================
CURRENCY = 'GBP'

# ==================== PRODUCTION SECURITY SETTINGS ====================
if not DEBUG:
    # HTTPS Settings
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000  # 1 year
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    
    # Security Headers
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_BROWSER_XSS_FILTER = True
    X_FRAME_OPTIONS = 'DENY'
    SECURE_REFERRER_POLICY = 'same-origin'

# ==================== SESSION SECURITY ====================
SESSION_COOKIE_AGE = 7200  # 2 hours
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_SAVE_EVERY_REQUEST = True

# ==================== AXES CONFIGURATION ====================
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = 1
AXES_LOCK_OUT_AT_FAILURE = True
AXES_LOCKOUT_TEMPLATE = 'accounts/lockout.html'
AXES_RESET_ON_SUCCESS = True
AXES_ENABLE_ACCESS_FAILURE_LOG = True  # Replaces USE_USER_AGENT functionality

# ==================== CONTENT SECURITY POLICY ====================
CSP_DEFAULT_SRC = ("'self'",)
CSP_STYLE_SRC = (
    "'self'", 
    "https://cdn.jsdelivr.net", 
    "https://cdnjs.cloudflare.com",
    "'unsafe-inline'",
)
CSP_SCRIPT_SRC = (
    "'self'", 
    "https://cdn.jsdelivr.net", 
    "https://cdnjs.cloudflare.com",
    "https://js.stripe.com",
    "https://js.stripe.com",
)
CSP_IMG_SRC = ("'self'", "data:", "https://via.placeholder.com")
CSP_FONT_SRC = ("'self'", "https://cdnjs.cloudflare.com")
CSP_CONNECT_SRC = ("'self'",)
CSP_FRAME_SRC = ("'self'", "https://js.stripe.com")

# ==================== RATE LIMITING ====================
RATELIMIT_ENABLE = True
RATELIMIT_VIEW = 'core.views.ratelimit_error'

# ==================== CSRF TRUSTED ORIGINS ====================
CSRF_TRUSTED_ORIGINS = config('CSRF_TRUSTED_ORIGINS', default='http://127.0.0.1:8000,http://localhost:8000').split(',')