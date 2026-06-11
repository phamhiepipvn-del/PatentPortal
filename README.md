# Patent Portal

A Django-based web application for patent family mapping, EPO patent search, and user management with admin approval workflow.

## Features

- **Patent Family Mapping** — Upload `.xlsx` files, convert to JSON with preview and download
- **EPO Patent Search** — Search European Patent Office publications via OPS API
- **Admin Approval Workflow** — Users sign up, admin approves access
- **Notifications** — In-app notifications + email via Resend
- **Feature Flags** — Toggle features on/off via admin panel
- **Docker Support** — Ready to deploy with Docker Compose

## Quick Start (Development)

```bash
# 1. Clone and set up
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# 2. Configure environment
copy .env.example .env
# Edit .env with your settings (EPO credentials, Resend API key, etc.)

# 3. Setup database
python manage.py migrate
python manage.py seed_features

# 4. Create admin user
python manage.py create_admin admin admin@example.com --password admin123

# 5. Run
python manage.py runserver
```

Visit `http://localhost:8000` — sign up, then approve yourself via `/admin/`.

## Docker Deployment

```bash
# Edit .env with production values first, then:
docker compose up --build
```

The app runs on `http://localhost:8000`. Postgres is auto-configured.

## Project Structure

```
config/                 # Django settings (base/dev/prod)
accounts/               # User auth & approval workflow
patent_mapping/         # Patent feature (Excel → JSON, EPO search)
notifications/          # Email + in-app notifications
features/               # Feature flag system
templates/              # Project-wide templates
```

## Credentials

Default admin (dev only): `admin` / `admin123`

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `DJANGO_SECRET_KEY` | Yes | Django secret key |
| `RESEND_API_KEY` | For email | Resend API key |
| `EPO_CLIENT_ID` | For EPO search | EPO OPS client ID |
| `EPO_CLIENT_SECRET` | For EPO search | EPO OPS client secret |
| `PATENT_FAMILY_MAPPING_DIR` | No | Path to PatentFamilyMapping (default: `../PatentFamilyMapping`) |
