# Patent Portal

A full-stack web application for patent family mapping and user management. Upload Excel files, convert to structured JSON, search EPO patent data, and manage users with an admin approval workflow. Built with Django, Cloud Firestore, Firebase Authentication, and HTMX.

---

## Table of Contents

- [Tech Stack](#tech-stack)
- [Architecture Overview](#architecture-overview)
- [Features](#features)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Configuration](#configuration)
  - [Database & Indexes](#database--indexes)
  - [Run the Application](#run-the-application)
  - [Docker](#docker)
- [Project Structure](#project-structure)
- [API Endpoints](#api-endpoints)
- [Firebase Optimization](#firebase-optimization)
- [Deployment](#deployment)
- [Development](#development)
- [License](#license)

---

## Tech Stack

| Layer               | Technology                                                         |
|---------------------|--------------------------------------------------------------------|
| **Backend**         | Django 5.x (server-rendered), Firebase Admin SDK                   |
| **Database**        | Cloud Firestore (NoSQL)                                            |
| **Authentication**  | Firebase Authentication (ID tokens, session-cached)                |
| **Email**           | Resend API (transactional emails)                                  |
| **Cache**           | Redis via django-redis (falls back to LocMemCache)                 |
| **Frontend**        | Django Templates, HTMX, Tailwind CSS                               |
| **Cloud Functions** | Firebase Cloud Functions (Firestore triggers, HTTP endpoints)      |
| **Containerization**| Docker, docker-compose                                             |
| **Proxy**           | Whitenoise (static files), Gunicorn (WSGI)                         |

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     Browser (HTMX + Tailwind)                │
├─────────────────────────────────────────────────────────────┤
│                     Django (Gunicorn)                        │
│  ┌─────────┐ ┌──────────┐ ┌──────────┐ ┌────────────────┐  │
│  │ Accounts│ │ Patent   │ │ Notif-   │ │ Admin Dashboard │  │
│  │ (Auth)  │ │ Mapping  │ │ ications │ │ (CRUD + Stats)  │  │
│  └────┬────┘ └────┬─────┘ └────┬─────┘ └───────┬────────┘  │
│       │           │            │               │            │
│       └───────┬───┴────────────┴───────────────┘            │
│               │                                            │
│         ┌─────▼─────┐   ┌──────────┐   ┌──────────────┐   │
│         │   Redis   │   │  Session │   │ Django Cache │   │
│         │  (Cache)  │   │ (Signed  │   │ (Token, User)│   │
│         │           │   │ Cookies) │   │              │   │
│         └───────────┘   └──────────┘   └──────────────┘   │
├─────────────────────────────────────────────────────────────┤
│              Firebase Admin SDK                             │
│  ┌────────────────┐  ┌──────────────────┐  ┌────────────┐  │
│  │ Cloud Firestore│  │ Firebase Auth    │  │ Cloud Func.│  │
│  │ (NoSQL DB)     │  │ (Token Verify)   │  │ (Triggers) │  │
│  └────────────────┘  └──────────────────┘  └────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

**Data flow:**
1. User authenticates via Firebase (ID token from client)
2. Django verifies token, stores user data in session (avoids Firestore read on every request)
3. All persistent data lives in Firestore — users, conversions, notifications, activity logs, feature flags
4. Redis caches token verification results (10 min TTL) and frequently-accessed documents
5. Cloud Functions handle async work: sending approval/rejection emails, maintaining aggregate counters

---

## Features

### Authentication & Authorization
- Sign up with email/password (pending admin approval)
- Login with Firebase ID token
- Two roles: **user** and **admin**
- Session-based auth for Django views, Bearer token for API calls
- Users cannot access the application until an admin approves their account

### User Management
- Profile editing (display name, email)
- Admin approval dashboard with paginated user list
- Approve, reject, or permanently delete users (removes both Firestore doc and Auth user)
- Admin user editor (change role, status, name, email)

### Patent Family Mapping
- Upload Excel files for conversion to structured JSON
- Search patents via EPO OPS API
- View conversion history with status tracking

### Notifications
- In-app notifications (read/unread)
- Mark individual or all notifications as read
- Unread badge with auto-refresh (HTMX polling every 60s)
- Transactional emails via Resend (approval, rejection, admin messages)

### Admin Dashboard
- Aggregate stats: total users (pending/approved/rejected), total conversions, recent 30-day conversions
- Stats read from Firestore counter document (`_admin/_stats`) — no full-collection scans
- Recent activity log feed

### Admin CRUD
- **Users** — paginated list with search, status/role filters, cursor pagination
- **Conversions** — paginated list with user/status filters, cursor pagination
- **Notifications** — send in-app + email notifications to any user
- **Feature Flags** — toggle features on/off at runtime (patent_mapping, etc.)
- **Activity Log** — full audit trail with user search, action type dropdown, date range

### Activity Logging
All significant actions are logged: login, signup, admin edits, user approval/rejection, feature toggles, notification sends. Log entries include timestamp, user email, action type, and optional details.

---

## Getting Started

### Prerequisites

- **Python 3.11+**
- **Firebase project** with Firestore and Authentication enabled
- **Resend account** for transactional email
- **Redis** (optional — falls back to local memory cache)
- **Node.js 18+** (only if deploying Cloud Functions)

### Installation

```bash
# Clone the repository
git clone https://github.com/your-org/patent-portal.git
cd patent-portal

# Create and activate virtual environment
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
# source .venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt
```

### Configuration

Copy the environment template and fill in your values:

```bash
cp .env.example .env
```

#### Environment Variables

| Variable                           | Required | Description                                   |
|------------------------------------|----------|-----------------------------------------------|
| `DJANGO_SECRET_KEY`                | Yes      | Django secret key (generate a long random one)|
| `DJANGO_DEBUG`                     | No       | Enable debug mode (`True`/`False`)            |
| `ALLOWED_HOSTS`                    | Yes      | Comma-separated hostnames                     |
| `FIREBASE_SERVICE_ACCOUNT_PATH`    | Yes      | Path to Firebase service account JSON file    |
| `FIREBASE_PROJECT_ID`              | Yes      | Firebase project ID                           |
| `FIREBASE_WEB_API_KEY`             | Yes      | Firebase Web API key                          |
| `RESEND_API_KEY`                   | Yes      | Resend API key for transactional email        |
| `RESEND_FROM_EMAIL`                | No       | Sender email address                          |
| `REDIS_URL`                        | No       | Redis connection string (`redis://...`)       |
| `EPO_CLIENT_ID`                    | No       | EPO OPS API client ID                         |
| `EPO_CLIENT_SECRET`                | No       | EPO OPS API client secret                     |
| `PATENT_FAMILY_MAPPING_DIR`        | No       | Path to external mapping directory            |
| `BASE_URL`                         | No       | Public base URL for email links               |

Place your Firebase service account key at `./firebase-service-account.json`.

### Database & Indexes

Firestore creates collections automatically on first document write. Deploy the composite indexes defined in `firestore.indexes.json`:

```bash
# Requires Firebase CLI and firebase-tools
firebase deploy --only firestore:indexes
```

Seed default feature flags:

```bash
python manage.py seed_features
```

### Run the Application

```bash
# Development server
python manage.py runserver 0.0.0.0:8000
```

Visit `http://localhost:8000`. Sign up, then ask an admin to approve your account from the approval dashboard.

### Docker

```bash
docker compose up --build
```

The Docker setup uses Gunicorn with 4 workers and `config.settings.prod`. Ensure your `.env` file is present with production-ready values.

---

## Project Structure

```
patent-portal/
├── accounts/                    # Authentication and user management
│   ├── templates/accounts/      # Templates (login, signup, profile, admin, approval)
│   ├── admin.py                 # (reserved)
│   ├── apps.py                  # Django app config
│   ├── firebase_user.py         # FirebaseUser and AnonymousFirebaseUser classes
│   ├── middleware.py             # FirebaseAuthMiddleware (session + bearer token auth)
│   ├── urls.py                   # URL routing
│   ├── utils.py                  # log_activity helper
│   ├── views.py                  # Signup, login, logout, profile, activity log
│   ├── views_admin.py            # Admin CRUD views (dashboard, users, conversions, notifications)
│   └── views_approval.py         # Approval workflow (approve, reject, delete user)
│
├── config/                      # Django configuration
│   ├── settings/
│   │   ├── base.py              # Shared settings (database, cache, middleware, apps)
│   │   ├── dev.py               # Development overrides (DEBUG=True, ALLOWED_HOSTS=*)
│   │   └── prod.py              # Production overrides
│   ├── urls.py                  # Root URL configuration
│   ├── wsgi.py                  # WSGI entry point (Gunicorn)
│   └── firebase.py              # Firebase Admin SDK helpers (verify_token, get_firestore_client)
│
├── dashboard/                   # Landing page
│   └── views.py
│
├── features/                    # Feature flag system
│   ├── services.py              # is_feature_active() helper
│   └── views.py                 # Create, toggle, delete features
│
├── notifications/               # In-app notifications + email
│   ├── services.py              # Resend email sending with professional templates
│   ├── views.py                 # List, mark read, mark all read, unread badge
│   ├── urls.py                  # Notification routes
│   └── context_processors.py    # Unread count for navbar
│
├── patent_mapping/              # Core business logic
│   └── views.py                 # Upload, convert, EPO search, history
│
├── lib/repositories/            # Firestore data access layer
│   ├── base.py                  # BaseRepository (CRUD, streaming, caching)
│   ├── notification.py          # NotificationRepository (mark_all_read, count_unread)
│   ├── conversion.py            # ConversionRepository
│   ├── feature.py               # FeatureRepository (list, toggle, seed, get_by_codename)
│   ├── user.py                  # UserRepository
│   ├── patent_search.py         # PatentSearchRepository
│   └── saved_search.py          # SavedSearchRepository
│
├── infra/functions/             # Cloud Functions (Firebase triggers)
│   ├── src/index.ts             # TypeScript source
│   ├── lib/index.js             # Compiled JavaScript
│   └── package.json             # Dependencies
│
├── templates/                   # Shared Django templates
│   └── base.html                # Base layout (nav, sidebar, dark mode support)
│
├── static/                      # Static assets
├── manage.py                    # Django management script
├── firestore.indexes.json       # Composite index definitions
├── docker-compose.yml           # Docker Compose configuration
├── Dockerfile                   # Docker image definition
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment variable template
└── .gitignore
```

---

## API Endpoints

### Django Views (Server-Rendered)

| URL Pattern                     | View                     | Auth Required | Description                 |
|---------------------------------|--------------------------|---------------|-----------------------------|
| `/`                             | `landing_page`           | No            | Redirect to dashboard/login |
| `/accounts/signup/`             | `signup_view`            | No            | Registration form           |
| `/accounts/login/`              | `login_view`             | No            | Login form                  |
| `/accounts/logout/`             | `logout_view`            | No            | Logout and clear session    |
| `/accounts/profile/`            | `profile_view`           | Yes           | Edit profile                |
| `/accounts/pending/`            | `pending_view`           | No            | Pending approval page       |
| `/accounts/activity-log/`       | `activity_log_view`      | Admin         | Audit trail                 |
| `/accounts/admin/dashboard/`    | `admin_dashboard`        | Admin         | Aggregate stats             |
| `/accounts/admin/users/`        | `admin_users`            | Admin         | Paginated user list         |
| `/accounts/admin/users/<uid>/`  | `admin_user_edit`        | Admin         | Edit user (role, status)    |
| `/accounts/admin/conversions/`  | `admin_conversions`      | Admin         | Paginated conversion list   |
| `/accounts/admin/conversions/<id>/delete/` | `admin_conversion_delete` | Admin | Delete conversion |
| `/accounts/admin/send-notification/` | `admin_send_notification` | Admin | Send notification |
| `/accounts/approval/`           | `approval_dashboard`     | Admin         | Paginated approval list     |
| `/accounts/approval/<uid>/approve/` | `approve_user`       | Admin         | Approve user                |
| `/accounts/approval/<uid>/reject/`  | `reject_user`        | Admin         | Reject user                 |
| `/accounts/approval/<uid>/delete/`  | `delete_user`        | Admin         | Delete user permanently     |
| `/notifications/`               | `notification_list`      | Yes           | Notification list           |
| `/notifications/mark-all-read/` | `mark_all_read_view`     | Yes           | Mark all as read            |
| `/notifications/<id>/read/`     | `mark_read`              | Yes           | Mark single as read         |
| `/notifications/unread-badge/`  | `unread_badge`           | Yes           | HTMX badge (auto-refresh)   |
| `/features/`                    | (create, toggle, delete) | Admin         | Feature flag management     |
| `/patent-mapping/`              | (upload, convert, search)| Yes           | Core business logic         |

---

## Firebase Optimization

This project is designed to minimize Firestore reads and associated costs:

| Optimization | Implementation | Impact |
|---|---|---|
| **Session caching** | User data (role, status, name, email) stored in Django session at login | Eliminates Firestore read on every authenticated page load |
| **User document cache** | `user:{uid}` cached for 60s via django.core.cache | Reduces repeated reads for the same user across requests |
| **Token verification cache** | `verify_token:{token}` cached for 600s in Redis | Avoids Firebase Auth HTTP call on every Bearer token request |
| **Aggregate counters** | Cloud Functions maintain `_admin/_stats` with user/conversion counts | Admin dashboard reads 1 document instead of streaming entire collections |
| **Composite indexes** | All query patterns covered by explicit indexes in `firestore.indexes.json` | Prevents full-collection scans, ensures query performance |
| **Cursor pagination** | Admin list views use `start_after()` cursor (25 per page) | Limits documents fetched per request, enables scalable browsing |
| **Unread count caching** | `notif:unread:{uid}` cached for 30s | Reduces notification count queries on every page |

---

## Deployment

### Production Checklist

```bash
# Set Django settings module
export DJANGO_SETTINGS_MODULE=config.settings.prod
```

- [ ] Generate a strong `DJANGO_SECRET_KEY` (use `python -c "import secrets; print(secrets.token_urlsafe(50))"`)
- [ ] Set `DJANGO_DEBUG=False`
- [ ] Configure `ALLOWED_HOSTS` with your domain(s)
- [ ] Enable HTTPS (`SECURE_SSL_REDIRECT=True`, `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True`)
- [ ] Set `SECURE_HSTS_SECONDS=31536000` after verifying HTTPS works
- [ ] Use a managed Redis instance (Redis Cloud, Upstash, etc.) and set `REDIS_URL`
- [ ] Deploy Firebase Cloud Functions:
  ```bash
  cd infra/functions
  npm install
  firebase deploy --only functions
  ```
- [ ] Deploy Firestore indexes:
  ```bash
  firebase deploy --only firestore:indexes
  ```
- [ ] Configure Resend domain verification for email sending
- [ ] Set `CSRF_TRUSTED_ORIGINS` to your domain(s)

### Docker Deployment

```bash
docker compose up --build -d
```

The Dockerfile uses `python:3.11-slim`, installs system dependencies for common database backends, collects static files, and serves via Gunicorn.

---

## Development

### Code Style

This project follows PEP 8 conventions. Imports are organized as:
1. Standard library
2. Third-party packages (Django, Firebase, etc.)
3. Local application modules

### Firebase Local Emulator (Optional)

```bash
firebase emulators:start --only firestore,auth
```

Then set `FIRESTORE_EMULATOR_HOST=localhost:8080` and `FIREBASE_AUTH_EMULATOR_HOST=localhost:9099` in your environment for local development without a live Firebase project.

### Adding a New Collection

1. Create a new repository class in `lib/repositories/` extending `BaseRepository`
2. Add it to the singleton exports in `lib/repositories/__init__.py`
3. Define composite indexes in `firestore.indexes.json` if the collection requires filtered or ordered queries

---

## License

Proprietary — all rights reserved.
