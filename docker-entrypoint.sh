#!/bin/sh
set -e

echo "Seeding features..."
python manage.py seed_features

echo "Collecting static files..."
python manage.py collectstatic --noinput

echo "Starting gunicorn..."
exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 4