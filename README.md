# FreJun - Room Booking API (Django DRF) - Skeleton

This repository contains a skeleton Django + DRF project implementing the FreJun take-home challenge.
It includes:
- Models, serializers, views for bookings, rooms, users, teams
- Concurrency-safe booking logic (transaction + select_for_update)
- Dockerfile & docker-compose for Postgres
- drf-yasg (Swagger) setup in urls
- Unit tests for core flows (tests.py)
- Fixtures script to create initial rooms (manage command style placeholder)

This is a skeleton to get you started — you still need to install dependencies and run migrations.

## Quick run (development)
1. Build & run with Docker Compose:
   ```bash
   docker-compose up --build
   ```
2. Create superuser if needed:
   ```bash
   docker-compose run web python manage.py createsuperuser
   ```
3. Seed rooms via admin or fixtures (a simple management command placeholder is included).

## Files of interest
- booking/ (app): models.py, serializers.py, views.py, urls.py, admin.py, tests.py
- frejun_booking/: Django project settings, urls, wsgi, asgi
- Dockerfile, docker-compose.yml, requirements.txt

