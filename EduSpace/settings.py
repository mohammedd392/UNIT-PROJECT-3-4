"""Django settings for EduSpace."""

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

# Load local environment variables
EDUSPACE_DIR = Path(__file__).resolve().parent
BASE_DIR = EDUSPACE_DIR.parent
if load_dotenv:
    load_dotenv(EDUSPACE_DIR / ".env")

# Runtime settings and allowed hosts
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "dev-only-change-this-before-deployment")
DEBUG = os.getenv("DJANGO_DEBUG", "True").lower() == "true"
railway_domain = os.getenv("RAILWAY_PUBLIC_DOMAIN", "").strip()
default_allowed_hosts = "127.0.0.1,localhost"
if railway_domain:
    default_allowed_hosts += f",{railway_domain}"
ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv("DJANGO_ALLOWED_HOSTS", default_allowed_hosts).split(",")
    if host.strip()
]

# Installed applications
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "EduSpace.accounts.apps.AccountsConfig",
    "EduSpace.spaces.apps.SpacesConfig",
    "EduSpace.bookings.apps.BookingsConfig",
    "EduSpace.reviews.apps.ReviewsConfig",
    "EduSpace.payments.apps.PaymentsConfig",
]

# Session, language, and authentication middleware
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "EduSpace.spaces.middleware.LanguagePreferenceMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# URL routing and template lookup
ROOT_URLCONF = "EduSpace.urls"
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
                "EduSpace.spaces.moderation.review_badge",
            ]
        },
    }
]
WSGI_APPLICATION = "EduSpace.wsgi.application"
ASGI_APPLICATION = "EduSpace.asgi.application"

# Use Railway PostgreSQL when DATABASE_URL is set; keep SQLite for local development.
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
if DATABASE_URL:
    import dj_database_url

    DATABASES = {
        "default": dj_database_url.parse(DATABASE_URL, conn_max_age=600)
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": EDUSPACE_DIR / "db.sqlite3",
        }
    }

# Password validation rules
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en"
# Disable gateway verification without test keys
MOYASAR_PUBLISHABLE_KEY = os.getenv("MOYASAR_PUBLISHABLE_KEY", "").strip()
MOYASAR_SECRET_KEY = os.getenv("MOYASAR_SECRET_KEY", "").strip()
if not MOYASAR_PUBLISHABLE_KEY.startswith("pk_test_") or not MOYASAR_SECRET_KEY.startswith(
    "sk_test_"
):
    MOYASAR_SECRET_KEY = ""
# Supported languages and booking time zone
LANGUAGES = [("ar", "العربية"), ("en", "English")]
TIME_ZONE = "Asia/Riyadh"
USE_I18N = True
USE_TZ = True

# Static stylesheets and scripts
STATIC_URL = "/static/"
STATIC_ROOT = EDUSPACE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}
# Storage for uploaded venue images
MEDIA_URL = "/media/"
MEDIA_ROOT = EDUSPACE_DIR / "media"

# Railway terminates HTTPS at its proxy.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
csrf_trusted_origins = os.getenv("DJANGO_CSRF_TRUSTED_ORIGINS", "").strip()
if not csrf_trusted_origins and railway_domain:
    csrf_trusted_origins = f"https://{railway_domain}"
CSRF_TRUSTED_ORIGINS = [
    origin.strip() for origin in csrf_trusted_origins.split(",") if origin.strip()
]

# Login, logout, and protected page redirects
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "spaces:home"
LOGOUT_REDIRECT_URL = "spaces:home"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Keep credentials out of the repository, including any tracked .env file.
SPACE_TRANSLATOR_URL = os.getenv("SPACE_TRANSLATOR_URL", "").strip() or "google"
SPACE_TRANSLATOR_SECRET = os.getenv("SPACE_TRANSLATOR_SECRET", "").strip()
