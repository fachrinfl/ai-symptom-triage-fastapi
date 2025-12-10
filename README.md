# AI Symptom Triage Backend API

FastAPI backend for the AI Symptom Triage system with OpenAI integration, PostgreSQL database, and comprehensive Swagger documentation.

## Features

- **Triage Session Management**: Create and manage triage sessions with adaptive questioning
- **AI-Powered Assessment**: OpenAI integration for intelligent triage assessment
- **Risk Assessment**: Automated risk level assessment (low/medium/high) with confidence scores
- **Admin Dashboard API**: Endpoints for viewing, filtering, and managing sessions
- **User Authentication**: JWT-based authentication for admin users
- **User Management**: Full CRUD operations for admin user accounts
- **Password Security**: Bcrypt password hashing with 72-byte limit enforcement
- **Swagger Documentation**: Interactive API documentation at `/docs`
- **Database Migrations**: Alembic for database schema management

## Tech Stack

- **FastAPI** - Modern, fast web framework
- **PostgreSQL** - Relational database
- **SQLAlchemy 2.0** - ORM for database operations
- **Alembic** - Database migrations
- **OpenAI API** - AI-powered triage assessment (gpt-4o-mini)
- **Pydantic 2.9** - Data validation and settings management
- **Uvicorn** - ASGI server
- **JWT (python-jose)** - JSON Web Token authentication
- **Bcrypt** - Password hashing
- **Email Validator** - Email validation for user accounts

## Setup

### Prerequisites

- Python 3.9+
- PostgreSQL database
- OpenAI API key

### Installation

1. **Create virtual environment:**

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. **Install dependencies:**

```bash
pip install -r requirements.txt
```

3. **Configure environment variables:**
   Create a `.env` file in the backend directory:

```env
DATABASE_URL=postgresql://user:password@localhost:5432/dbname
OPENAI_API_KEY=your_openai_api_key
ENVIRONMENT=dev
CORS_ORIGINS=http://localhost:3000,http://localhost:8081
JWT_SECRET_KEY=your-super-secret-key-change-in-production
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=1440
```

**Important**: Change `JWT_SECRET_KEY` to a secure random string in production!

4. **Run database migrations:**

```bash
alembic upgrade head
```

5. **Start the server:**

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

## API Documentation

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

## API Endpoints

### Triage Endpoints (Public)

- `POST /api/triage/start` - Start a new triage session
- `POST /api/triage/next-question` - Submit answer and get next question
- `GET /api/triage/result?session_id={uuid}` - Get triage result

### Authentication Endpoints

- `POST /api/admin/auth/login` - Authenticate admin user and get JWT token

### User Management Endpoints (Protected - Requires JWT)

- `GET /api/admin/users` - List all users (with pagination and search)
- `GET /api/admin/users/{user_id}` - Get user by ID
- `POST /api/admin/users` - Create new admin user
- `PUT /api/admin/users/{user_id}` - Update user
- `DELETE /api/admin/users/{user_id}` - Delete user

### Admin Session Endpoints (Protected - Requires JWT)

- `GET /api/admin/sessions` - List sessions with filtering (risk level, date range, search)
- `GET /api/admin/sessions/{session_id}` - Get detailed session information

### Health Check

- `GET /health` - Health check endpoint
- `GET /` - Root endpoint with API information

## Database Migrations

### Create a new migration:

```bash
alembic revision --autogenerate -m "description"
```

### Apply migrations:

```bash
alembic upgrade head
```

### Rollback migration:

```bash
alembic downgrade -1
```

## Project Structure

```
backend/
├── app/
│   ├── api/
│   │   ├── deps.py        # Dependencies (database, auth)
│   │   └── routes/        # API route handlers
│   │       ├── admin.py   # Admin session endpoints
│   │       ├── auth.py    # Authentication endpoints
│   │       ├── triage.py  # Triage endpoints
│   │       └── users.py   # User management endpoints
│   ├── core/
│   │   ├── config.py      # Application settings
│   │   └── database.py    # Database connection
│   ├── models/            # SQLAlchemy models
│   │   ├── triage_session.py
│   │   ├── triage_answer.py
│   │   └── user.py
│   ├── schemas/           # Pydantic schemas
│   │   ├── admin.py       # Admin response schemas
│   │   ├── triage.py      # Triage request/response schemas
│   │   └── user.py        # User schemas
│   ├── services/          # Business logic
│   │   ├── openai_service.py  # OpenAI integration
│   │   └── triage_engine.py   # Triage session logic
│   ├── utils/            # Utility functions
│   │   ├── auth.py        # JWT and password utilities
│   │   └── logging.py     # Logging configuration
│   └── main.py            # FastAPI application
├── alembic/               # Database migrations
├── tests/                 # Test files
└── requirements.txt       # Python dependencies
```

## Development

### Running in development mode:

```bash
uvicorn app.main:app --reload
```

### Running tests:

```bash
pytest
```

## Environment Variables

- `DATABASE_URL` - PostgreSQL connection string
- `OPENAI_API_KEY` - OpenAI API key
- `ENVIRONMENT` - Environment (dev, staging, production)
- `CORS_ORIGINS` - Comma-separated allowed CORS origins
- `JWT_SECRET_KEY` - Secret key for JWT token signing (change in production!)
- `JWT_ALGORITHM` - JWT algorithm (default: HS256)
- `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` - Token expiration time in minutes (default: 1440 = 24 hours)

## Authentication

The API uses JWT (JSON Web Tokens) for authentication:

1. **Login**: POST to `/api/admin/auth/login` with email and password
2. **Get Token**: Response includes `access_token` and user information
3. **Use Token**: Include `Authorization: Bearer <token>` header in protected endpoints
4. **Token Expiration**: Tokens expire after the configured time (default: 24 hours)

### Protected Endpoints

All `/api/admin/*` endpoints (except `/api/admin/auth/login`) require authentication:

- User management endpoints
- Admin session endpoints

## Database Models

### TriageSession

- Stores triage session information (age, gender, symptom, risk level, etc.)
- Links to multiple TriageAnswer records
- Tracks completion status and assessment results

### TriageAnswer

- Stores individual question-answer pairs
- Maintains question metadata (text, type, options)
- Ordered by sequence number

### User

- Stores admin user accounts
- Passwords are hashed using bcrypt
- Supports active/inactive status

## Notes

- The API uses async/await for better performance
- All inputs are validated using Pydantic schemas
- Database operations use SQLAlchemy 2.0 ORM
- OpenAI integration uses gpt-4o-mini model for cost efficiency
- Error handling includes fallbacks for OpenAI API failures
- CORS is configured for mobile app and admin web origins
- Passwords are hashed with bcrypt (72-byte limit enforced)
- JWT tokens are used for stateless authentication
- All admin endpoints require valid JWT authentication
