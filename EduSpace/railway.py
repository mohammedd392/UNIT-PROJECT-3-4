"""Railway production settings. Local development uses EduSpace.settings."""
import os
import secrets
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

os.environ["PYTHON_DOTENV_DISABLED"] = "1"
from .settings import *  # noqa: F403,E402

DEBUG = False
domain = os.environ.get("RAILWAY_PUBLIC_DOMAIN", "")
if not domain or not os.environ.get("RAILWAY_VOLUME_MOUNT_PATH"):
    raise ImproperlyConfigured("Generate a Railway domain and attach a volume at /data.")
data = Path(os.environ["RAILWAY_VOLUME_MOUNT_PATH"])
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    key_path = data / ".django-secret"
    if not key_path.exists():
        with key_path.open("x", encoding="ascii") as stream:
            stream.write(secrets.token_urlsafe(64))
        key_path.chmod(0o600)
    SECRET_KEY = key_path.read_text(encoding="ascii").strip()

ALLOWED_HOSTS = [domain]
CSRF_TRUSTED_ORIGINS = ["https://" + domain]
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
DATABASES = {
    "default": dj_database_url.parse(
        os.environ["DATABASE_URL"], conn_max_age=60, conn_health_checks=True
    )
}
if DATABASES["default"]["ENGINE"] != "django.db.backends.postgresql":
    raise ImproperlyConfigured("Railway requires a PostgreSQL DATABASE_URL.")

STORAGES = {
    "default": {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": os.environ["MEDIA_BUCKET"],
            "access_key": os.environ["MEDIA_ACCESS_KEY_ID"],
            "secret_key": os.environ["MEDIA_SECRET_ACCESS_KEY"],
            "region_name": os.environ["MEDIA_REGION"],
            "endpoint_url": os.environ["MEDIA_ENDPOINT"],
            "addressing_style": "virtual",
            "signature_version": "s3v4",
            "file_overwrite": False,
            "querystring_auth": True,
            "querystring_expire": 3600,
        },
    },
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
MEDIA_ROOT = data / "media"
STATIC_ROOT = BASE_DIR / "staticfiles"
MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")
ROOT_URLCONF = "EduSpace.railway_urls"
