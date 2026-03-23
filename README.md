# LIMitless ID

> A Context-Aware Identity Management API and OAuth 2.0 Sandbox environment.

LIMitless ID is a comprehensive, full-stack identity management system. It provides secure user authentication, Google OAuth 2.0 integration, JWT-based session management, and a dedicated OAuth Sandbox for testing third-party client integrations with Attribute-Based Access Control (ABAC).

**Live Deployment:** [https://limitless-id.dev/](https://limitless-id.dev/)

---

## Tech Stack

**Backend Engine:**
- Django 4.x & Django REST Framework (DRF)
- PostgreSQL 15 (Relational Database)
- SimpleJWT (JSON Web Token Authentication)
- Django-Allauth (OAuth 2.0 / Social Logins)

**Frontend Interface:**
- React 18 + Vite
- Tailwind CSS (Styling)
- Lucide React (Icons)
- Axios (API Client)

**Infrastructure & Deployment:**
- Docker & Docker Compose (V2)
- Nginx (Reverse Proxy & Static/Media serving)
- Gunicorn (WSGI HTTP Server)
- Let's Encrypt / Certbot (SSL/HTTPS)

---

## Prerequisites

Ensure you have the following installed on your local machine:
- [Python 3.8+](https://www.python.org/downloads/)
- [Node.js 20+](https://nodejs.org/)
- [PostgreSQL](https://www.postgresql.org/download/) (If running bare-metal locally)
- [Docker & Docker Compose](https://docs.docker.com/get-docker/) (V2 required)
- Git

---

## Local Development (2 Terminals)

For the best debugging experience with real-time hot-reloading and tracebacks, run the backend and frontend in two separate terminals. Do not use Docker for active business-logic debugging.

### Terminal 1: Backend Setup
```bash
# 1. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Apply database migrations
python manage.py migrate

# 4. Create a superuser (Admin)
python manage.py createsuperuser

# 5. Start the development server
python manage.py runserver
```

### Terminal 2: Frontend Setup
```bash
# 1. Navigate to the frontend directory
cd identity-frontend

# 2.Install Node modules (first time only)
npm install

# 3. Start the Vite development server
npm run dev
```

## Local Development (Docker)
```bash
# 1. Build and start the local containers
docker compose up --build -d

# 2.Check logs if something crashes
docker compose logs -f
```

## Access Points
- Frontend App: http://localhost:5173
- Django Admin: http://localhost:8000/admin
- API Swagger Docs: http://localhost:8000/api/docs/

## Environment Setup
This project uses environment variables for security. The real `.env` file is NOT included in this repository.

1. Copy the template file:
   `cp .env.example .env`
2. Open the newly created `.env` file.
3. **IMPORTANT:** Replace the placeholder values with the real API keys provided in **Appendix D of my Final FYP Report**.

## Environment Variables
This project relies heavily on environment variables. You need to create two separate .env files.

1. Backend .env
Create a .env file in the root directory of the backend project:
```
# Security
SECRET_KEY=django-insecure-your-local-secret-key-here
DEBUG=True

# Database (Ensure your local PostgreSQL matches these)
DB_NAME=limitless_db
DB_USER=postgres
DB_PASSWORD=your_local_db_password
DB_HOST=localhost
DB_PORT=5432

# Google OAuth Credentials
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret

# Network & CORS (Strictly Local)
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:5173,[http://127.0.0.1:5173](http://127.0.0.1:5173)
GOOGLE_CALLBACK_URL=http://localhost:8000/accounts/google/login/callback/
```

2.  Frontend .env
Create a .env file in the identity-frontend/ directory:
```
VITE_API_BASE_URL=[http://127.0.0.1:8000](http://127.0.0.1:8000)
```

## Testing 
- python -m pytest profiles/tests
```bash
============================== test session starts ==============================
platform win32 -- Python 3.13.7, pytest-9.0.1, pluggy-1.6.0
django: version: 6.0.2, settings: fyp_identity_api.settings (from ini)
rootdir: C:\Users\lim42\Documents\django_projects\fyp_identity_api
configfile: pytest.ini
plugins: Faker-38.0.0, hypothesis-6.148.7, django-4.11.1
collected 12 items                                                               

profiles\tests\test_abac_strategies.py ....                                [ 33%]
profiles\tests\test_api_workflows.py ..                                    [ 50%]
profiles\tests\test_gdpr_and_audit.py ...                                  [ 75%]
profiles\tests\test_zero_trust_guards.py ...                               [100%]

============================== 12 passed in 13.56s ==============================
```

## API Routes List
The backend exposes several key RESTful endpoints. For full documentation, visit the Swagger UI at /api/docs/.
1. /api/profiles/health/ - System health check and status
2. /api/docs/ - Swagger UI / OpenAPI Documentation
3. /api/login/ - Obtain JWT access & refresh tokens
4. /api/profiles/register/ - Register a new user identity
5. /api/profiles/me/ - Retrieve or update current user profile (Supports X-Context-Identity header)
6. /api/profiles/<uuid>/ - Fetch third-party identity payload via UUID and Context
7. /api/profiles/developer/key/ - Generate or retrieve server-to-server API Key
8. /api/profiles/export/ - GDPR compliance data export

