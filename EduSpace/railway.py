"""Settings for a single Railway instance with a persistent volume."""
import os
import secrets
from pathlib import Path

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
DATABASES["default"]["NAME"] = data / "db.sqlite3"
MEDIA_ROOT = data / "media"
STATIC_ROOT = BASE_DIR / "staticfiles"
MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")
ROOT_URLCONF = "EduSpace.railway_urls"
