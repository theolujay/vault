"""
Base Django settings shared across all environments.
"""

from datetime import timedelta
from pathlib import Path

from ._utils import get_env

BASE_DIR = Path(__file__).resolve().parent.parent.parent

# ============================================================================
# CORE DJANGO SETTINGS
# ============================================================================
SECRET_KEY = get_env("SECRET_KEY")
DEBUG = str(get_env("DEBUG", "False")).lower() == "true"
ENVIRONMENT = get_env("ENVIRONMENT", "development")
ALLOWED_HOSTS = [
    host.strip() for host in get_env("ALLOWED_HOSTS", "").split(",") if host.strip()
]
INTERNAL_IPS = [
    ip.strip() for ip in get_env("INTERNAL_IPS", "").split(",") if ip.strip()
]
ADMIN_URL = get_env("DJANGO_ADMIN_URL", "admin/")

AUTH_USER_MODEL = "accounts.User"
APPEND_SLASH = True

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "django_celery_results",
    "django_celery_beat",
    "apps.accounts",
    "apps.savings",
    "apps.withdrawals",
    "apps.portfolio",
    "apps.notifications",
    "apps.config_manager",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "vault.urls"
WSGI_APPLICATION = "vault.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# ============================================================================
# AUTHENTICATION AND PASSWORD VALIDATION
# ============================================================================
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ============================================================================
# INTERNATIONALIZATION
# ============================================================================
LANGUAGE_CODE = "en-us"
TIME_ZONE = "Africa/Lagos"
USE_I18N = True
USE_TZ = True

# ============================================================================
# STATIC AND MEDIA FILES
# ============================================================================
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ============================================================================
# DATABASE
# ============================================================================
DATABASE_URL = get_env("DATABASE_URL", f"sqlite:///{BASE_DIR / 'db.sqlite3'}")
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}
if DATABASE_URL and not DATABASE_URL.startswith("sqlite"):
    import dj_database_url

    db_config = dj_database_url.config(
        default=DATABASE_URL,
        conn_health_checks=True,
    )
    DATABASES = {"default": db_config}

# ============================================================================
# EMAIL
# ============================================================================
EMAIL_BACKEND = get_env(
    "EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend"
)
EMAIL_HOST = get_env("EMAIL_HOST")
EMAIL_PORT = int(get_env("EMAIL_PORT", 587))
EMAIL_HOST_USER = get_env("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = get_env("EMAIL_HOST_PASSWORD")
EMAIL_USE_TLS = str(get_env("EMAIL_USE_TLS", "True")).lower() == "true"
DEFAULT_FROM_EMAIL = get_env("DEFAULT_FROM_EMAIL", "noreply@vault.dev")
SUPPORT_EMAIL = get_env("SUPPORT_EMAIL", "support@vault.dev")
EMAIL_TIMEOUT = 30

if DEBUG:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# ============================================================================
# DRF AND JWT
# ============================================================================
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "100/day",
        "user": "1000/hour",
    },
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(hours=1),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=30),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
}

# ============================================================================
# CORS
# ============================================================================
CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in get_env("CORS_ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
]
CORS_ALLOW_ALL_ORIGINS = (
    str(get_env("CORS_ALLOW_ALL_ORIGINS", "false")).lower() == "true"
)
CORS_ALLOW_CREDENTIALS = True

# ============================================================================
# CELERY
# ============================================================================
CELERY_BROKER_URL = get_env("CELERY_BROKER_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = get_env(
    "CELERY_RESULT_BACKEND", "redis://localhost:6379/0"
)
CELERY_TIMEZONE = "Africa/Lagos"
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
CELERY_TASK_SEND_SENT_EVENT = True
CELERY_WORKER_SEND_TASK_EVENTS = True
CELERY_WORKER_HIJACK_ROOT_LOGGER = False
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_REJECT_ON_WORKER_LOST = True
CELERY_TASK_SOFT_TIME_LIMIT = 300
CELERY_TASK_TIME_LIMIT = 600
CELERY_RESULT_EXPIRES = 3600

CELERY_TASK_DEFAULT_QUEUE = "default"
CELERY_TASK_ROUTES = {
    "withdrawals.tasks.*": {"queue": "withdrawals", "priority": 9},
    "notifications.tasks.*": {"queue": "notifications", "priority": 8},
    "reconciliation.tasks.*": {"queue": "reconciliation", "priority": 5},
}
CELERY_BEAT_SCHEDULE = {}

# ============================================================================
# COWRYWISE EMBED API
# ============================================================================
COWRYWISE_API_KEY = get_env("COWRYWISE_API_KEY")
COWRYWISE_API_BASE_URL = get_env(
    "COWRYWISE_API_BASE_URL", "https://api.cowrywise.com"
)
COWRYWISE_SANDBOX = str(get_env("COWRYWISE_SANDBOX", "true")).lower() == "true"

# ============================================================================
# MISC
# ============================================================================
DATA_UPLOAD_MAX_NUMBER_FIELDS = 5000
DATA_UPLOAD_MAX_MEMORY_SIZE = int(
    get_env("DATA_UPLOAD_MAX_MEMORY_SIZE", 2 * 1024 * 1024)
)
FILE_UPLOAD_MAX_MEMORY_SIZE = int(
    get_env("FILE_UPLOAD_MAX_MEMORY_SIZE", 2 * 1024 * 1024)
)
