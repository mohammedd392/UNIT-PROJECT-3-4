FROM python:3.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DJANGO_SETTINGS_MODULE=EduSpace.railway
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn==27.0.1 whitenoise==6.12.0 "psycopg[binary]>=3.2,<4" "dj-database-url>=3,<4" "django-storages[s3]>=1.14.6,<2"
COPY manage.py .
COPY EduSpace/ EduSpace/
CMD ["sh", "-c", "python manage.py collectstatic --noinput && python manage.py migrate --noinput && exec gunicorn EduSpace.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --threads 4"]
