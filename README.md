# LIMitless ID

> An Identity Management API and OAuth 2.0 Sandbox environment.

LIMitless ID is a comprehensive, full-stack identity management system. It provides secure user authentication, Google OAuth 2.0 integration, JWT-based session management, and a dedicated OAuth Sandbox for testing third-party client integrations. 

Deployment Link: https://limitless-id.dev/

## Tech Stack

**Backend Engine:**
- Django 4.x & Django Rest Framework (DRF)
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

Before you even think about cloning this repository, ensure you have the following installed on your local machine:
- [Python 3.8+](https://www.python.org/downloads/)
- [Node.js 20+](https://nodejs.org/)
- [PostgreSQL](https://www.postgresql.org/download/) (If running bare-metal locally)
- [Docker & Docker Compose](https://docs.docker.com/get-docker/) (V2 required)
- Git

---

## Local Development (2 terminal)
For the best debugging experience with real-time hot-reloading and tracebacks, run the backend and frontend in two separate terminals. Do not use Docker for active business-logic debugging
### 1 terminal Backend
#### 1. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

#### 2. Install dependencies
pip install -r requirements.txt

#### 3. Apply database migrations
python manage.py migrate

#### 4. Create a superuser (Admin)
python manage.py createsuperuser

#### 5. Start the development server
python manage.py runserver

### 2. terminal frontend
### 1. Navigate to the frontend directory
cd identity-frontend

### 2. Install Node modules (first time only)
npm install

### 3. Start the Vite development server
npm run dev

Access: Open your browser and navigate to http://localhost:5173. The Django Admin panel is at http://localhost:8000/admin.
---

## Local Development (Docker)
### Build and start the local containers
docker compose up --build -d

### Check logs if something crashes
docker compose logs -f
---

## Environment Variables

This project relies heavily on environment variables. Create a `.env` file in the **root directory** of the backend. 

### `.env` Template
```env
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

Create another .env file in the identity-frontend directory:
    VITE_API_BASE_URL=[http://127.0.0.1:8000](http://127.0.0.1:8000)


