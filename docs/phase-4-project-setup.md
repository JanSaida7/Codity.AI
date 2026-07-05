# Phase 4 - Project Setup

## Goal

Scaffold the FastAPI application, configure PostgreSQL, set up SQLAlchemy with Alembic migrations, implement logging, and bootstrap the project for feature development.

## What Has Been Created

### 1. Folder Structure

The complete folder structure from Phase 3 has been implemented with all necessary directories:

```
backend/
├── app/
│   ├── api/routes/         # HTTP endpoints (empty, ready for routes)
│   ├── api/schemas/        # Pydantic models (empty, ready for schemas)
│   ├── domain/
│   │   └── models.py       # SQLAlchemy ORM models
│   ├── database/
│   │   ├── engine.py       # SQLAlchemy engine
│   │   ├── session.py      # Session management
│   │   └── migrations/     # Alembic setup
│   ├── repositories/       # Empty, ready for repositories
│   ├── services/           # Empty, ready for services
│   ├── workers/            # Empty, ready for worker code
│   ├── schedulers/         # Empty, ready for scheduler code
│   ├── utils/
│   │   ├── logging.py      # Structured JSON logging
│   │   ├── security.py     # JWT and password utilities
│   │   └── errors.py       # Custom exceptions
│   ├── middleware/         # Empty, ready for middleware
│   ├── config.py           # Environment configuration
│   ├── dependencies.py     # Dependency injection setup
│   └── main.py             # FastAPI app factory
├── tests/
│   ├── unit/               # Empty, ready for unit tests
│   ├── integration/        # Empty, ready for integration tests
│   └── fixtures/           # Empty, ready for test fixtures
├── requirements.txt
├── .env.example
├── alembic.ini
├── Dockerfile
├── docker-compose.yml
└── README.md
```

### 2. Configuration Management

**app/config.py** uses Pydantic Settings to load configuration from environment variables.

Key features:
- Type-safe environment variable loading
- Default values for local development
- Validation with custom error messages
- Easy switching between dev/test/prod environments

Settings include:
- Database URL
- JWT configuration
- API host and port
- Worker configuration
- Scheduler configuration
- Logging level

### 3. Database Setup

**app/database/engine.py** creates the SQLAlchemy engine with:
- Connection pooling (QueuePool)
- Health checks (`pool_pre_ping=True`)
- Debug SQL logging in development mode
- Optimal pool configuration for production

**app/database/session.py** provides session management:
- Context manager for safe session lifecycle
- Automatic cleanup

### 4. ORM Models

**app/domain/models.py** defines all SQLAlchemy models with:

13 tables as designed in Phase 2:
- **users**: User accounts with email and password hash
- **organizations**: Tenant boundaries
- **organization_members**: User-organization mapping with roles
- **projects**: Groups queues within organizations
- **queues**: Logical execution lanes with concurrency limits
- **retry_policies**: Retry configuration
- **jobs**: Central job state and lifecycle
- **job_executions**: Execution history
- **workers**: Background worker processes
- **worker_heartbeats**: Worker health metrics
- **job_logs**: Structured job logs
- **scheduled_jobs**: Future job activations
- **dead_letter_queue**: Failed jobs

Features:
- UUID primary keys for distributed creation
- Proper relationships and cascade behavior
- Strategic indexes for common queries
- Column constraints (non-null, unique, defaults)
- Timestamp columns for auditability
- JSON fields for flexible metadata

### 5. FastAPI Application

**app/main.py** provides:
- Application factory pattern
- CORS middleware setup
- Health check endpoint
- Root endpoint
- Custom exception handler for CodeityException
- Startup and shutdown events
- OpenAPI documentation (auto-generated)

The app is ready to include routes as they're implemented.

### 6. Dependency Injection

**app/dependencies.py** sets up:
- Database session dependency (`get_db`)
- Authentication dependency (`get_current_user`)
- JWT token extraction and validation
- Service factory functions (template provided)

Uses FastAPI's `Depends` system for clean, testable wiring.

### 7. Security Utilities

**app/utils/security.py** provides:
- Password hashing with bcrypt
- JWT token creation and verification
- Configurable token expiration
- Safe password verification

### 8. Logging

**app/utils/logging.py** provides:
- Structured JSON logging for production
- Configurable log levels
- Custom JSONFormatter for easy log aggregation
- Suppression of noisy loggers (SQLAlchemy)

Logs include: timestamp, level, logger name, message, module, function, line number, and exception details.

### 9. Error Handling

**app/utils/errors.py** defines custom exceptions:
- CodeityException: Base class
- NotFoundError (404)
- ValidationError (400)
- UnauthorizedError (401)
- ForbiddenError (403)
- ConflictError (409)
- JobClaimError (409)
- WorkerError (500)
- SchedulerError (500)

Each exception carries: message, machine-readable code, and HTTP status code.

### 10. Database Migrations with Alembic

**alembic.ini** configures Alembic to:
- Connect to the database from `config.py`
- Use the models from `app/domain/models.py`
- Manage versions in `app/database/migrations/versions/`

**app/database/migrations/env.py** sets up:
- Automatic migration detection from SQLAlchemy models
- Support for both online and offline migrations
- Proper environment variable substitution

Workflow:
```bash
# Generate migration from model changes
alembic revision --autogenerate -m "Add users table"

# Apply to database
alembic upgrade head

# Rollback one step
alembic downgrade -1
```

### 11. Docker Configuration

**Dockerfile** builds a Python 3.12 image with:
- System dependencies (gcc, postgresql-client)
- Python dependencies from requirements.txt
- Exposes port 8000
- Runs uvicorn with live reload support

**docker-compose.yml** sets up local development with:
- PostgreSQL 16 service with persistent data
- API service with hot-reload
- Health checks
- Automatic startup order

### 12. Python Dependencies

**requirements.txt** includes production-ready packages:

Core frameworks:
- fastapi 0.104.1
- uvicorn 0.24.0

Database:
- sqlalchemy 2.0.23
- psycopg2-binary 2.9.9
- alembic 1.12.1

Validation and security:
- pydantic 2.5.0
- pydantic-settings 2.1.0
- python-jose 3.3.0
- passlib 1.7.4

Scheduling:
- apscheduler 3.10.4

Testing:
- pytest 7.4.3
- pytest-asyncio 0.21.1
- factory-boy 3.3.0

### 13. Environment Configuration

**.env.example** provides template with sensible defaults:
- PostgreSQL connection string for local development
- JWT configuration
- API host and port
- Worker and scheduler settings
- Logging configuration

## How to Verify Setup

### Quick Start (Windows PowerShell)

```powershell
# Navigate to backend
cd backend

# Run setup script (one-time)
.\setup.ps1

# Start the API
python run_dev.py
```

### Quick Start (Linux/macOS)

```bash
# Navigate to backend
cd backend

# Run setup script (one-time)
chmod +x setup.sh
./setup.sh

# Start the API
python run_dev.py
```

### Manual Setup Steps

```bash
# Start the API
uvicorn app.main:app --reload

# In another terminal, check health
curl http://localhost:8000/health

# Expected response:
# {"status":"healthy"}
```

### 3. Verify Database Connection

```bash
# Check that models are registered with SQLAlchemy
python -c "from app.domain.models import Base; print(f'Models: {len(Base.registry.mappers)}')"

# Should print the number of models (13)
```

### 4. Verify Logging

```bash
# Make a request to see structured logs
curl http://localhost:8000/

# Check console for JSON-formatted logs
```

### 5. Verify Configuration

```bash
python -c "from app.config import settings; print(f'Debug: {settings.debug}'); print(f'Database: {settings.database_url}')"
```

## Architecture Review

The setup follows all Phase 1, 2, and 3 principles:

1. **Clean Architecture**
   - API layer (main.py, routes/)
   - Application layer (services/)
   - Domain layer (domain/models.py)
   - Data access layer (repositories/)
   - Infrastructure layer (database/, config.py)

2. **Dependency Injection**
   - FastAPI's Depends system for automatic wiring
   - Centralized in dependencies.py
   - Easy to test with mocks

3. **Database Best Practices**
   - SQLAlchemy 2.0 with proper type hints
   - Connection pooling and health checks
   - Migrations with Alembic
   - Comprehensive models with constraints and indexes

4. **Security**
   - Password hashing with bcrypt
   - JWT authentication
   - Secure token verification
   - Role-based access control structure in place

5. **Observability**
   - Structured JSON logging
   - Custom exceptions with error codes
   - HTTP status code mapping
   - Logging on startup/shutdown

6. **Containerization**
   - Docker and docker-compose for reproducible environments
   - Health checks
   - Persistent database volumes
   - Hot-reload for development

7. **Configuration Management**
   - Environment-based configuration
   - Type-safe with Pydantic
   - Sensible defaults
   - Easy to override

## Design Decisions Explained

### Why UUID Primary Keys?

UUIDs are used instead of auto-incrementing integers because:
- Workers and API instances can create records independently without coordination
- Distributed creation is simpler
- IDs are non-sequential and non-predictable
- Good for security

### Why Connection Pooling?

The `QueuePool` with `pool_pre_ping=True` ensures:
- Connections are reused across requests
- Dead connections are detected and recreated
- No connection exhaustion
- Better performance under load

### Why Structured JSON Logging?

JSON logging enables:
- Easy parsing in log aggregation services (ELK, Datadog, etc.)
- Machine-readable structured data
- Automatic correlation of logs across services
- Better searchability in production

### Why Alembic for Migrations?

Alembic enables:
- Version control for schema changes
- Automatic detection of changes from models
- Rollback capability
- Team collaboration on migrations

### Why Context Manager for Sessions?

The context manager pattern ensures:
- Sessions are always closed
- No resource leaks
- Clean exception handling
- Testability

## Ready for Phase 5

The project skeleton is now complete with:
- ✅ FastAPI app configured and running
- ✅ PostgreSQL connected and pooled
- ✅ SQLAlchemy models fully defined
- ✅ Alembic migrations ready to track changes
- ✅ Structured logging in place
- ✅ Security utilities (hashing, JWT)
- ✅ Error handling framework
- ✅ Dependency injection wired
- ✅ Docker and docker-compose for local development
- ✅ Configuration management with environment variables

The next phase (Phase 5) will implement the first feature module: **Authentication**. This will include:
1. User registration endpoint
2. Login endpoint
3. Token refresh (optional)
4. Protected route examples
5. Unit and integration tests

After authentication, subsequent phases will add:
- Organization and project management
- Queue management
- Job submission and lifecycle
- Worker execution
- Scheduling
- Dashboard UI

## Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'app'"

**Solution**: Make sure you're running commands from the `backend` directory.

```bash
cd backend
python run_dev.py
```

### Issue: "Database connection refused"

**Solution**: Start PostgreSQL with docker-compose.

```bash
docker-compose up postgres -d
# Wait 3-5 seconds for it to start
```

### Issue: "Cannot find .env file"

**Solution**: Copy the example file.

```bash
cp .env.example .env
```

### Issue: "alembic: command not found"

**Solution**: Install dependencies first.

```bash
pip install -r requirements.txt
```

### Issue: "Address already in use" (port 8000)

**Solution**: Either stop the previous process or use a different port.

```bash
# Kill the process using port 8000
lsof -i :8000 | grep LISTEN | awk '{print $2}' | xargs kill -9

# Or use a different port
uvicorn app.main:app --port 8001
```

### Issue: "Connection refused" when running migrations

**Ensure PostgreSQL is running**:
```bash
docker-compose ps
# postgres should show "Up"

# If not running:
docker-compose up postgres -d
```

### Quick Verification

Before trying to start the API, run the minimal test:

```bash
python test_minimal.py
```

This will check all imports and report any issues.
