# Backend - Codity AI Job Scheduling Platform

Production-grade backend for distributed job scheduling built with FastAPI, SQLAlchemy, and PostgreSQL.

## Quick Start

### Windows (PowerShell)

```powershell
# One-time setup
.\setup.ps1

# Start API
python run_dev.py
```

### Linux/macOS (Bash)

```bash
# One-time setup
chmod +x setup.sh
./setup.sh

# Start API
python run_dev.py
```

### Manual Setup

1. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment**
   ```bash
   cp .env.example .env
   ```
   Edit `.env` with your settings. For local development with Docker PostgreSQL, the default values work.

4. **Start PostgreSQL** (if using Docker)
   ```bash
   docker-compose up postgres -d
   ```

5. **Initialize database**
   ```bash
   cd app/database/migrations
   alembic upgrade head
   cd ../../../
   ```

6. **Run the API server**
   ```bash
   uvicorn app.main:app --reload
   ```
   The API will be available at `http://localhost:8000`
   - OpenAPI docs: `http://localhost:8000/docs`
   - ReDoc: `http://localhost:8000/redoc`

### Docker Development

1. **Start the entire stack**
   ```bash
   docker-compose up
   ```
   This starts PostgreSQL and the API server with hot-reload.

2. **Run migrations in container**
   ```bash
   docker-compose exec api alembic upgrade head
   ```

## Project Structure

```
backend/
├── app/
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration management
│   ├── dependencies.py      # Dependency injection
│   ├── api/
│   │   ├── routes/          # API endpoints
│   │   └── schemas/         # Request/response models
│   ├── domain/
│   │   └── models.py        # SQLAlchemy ORM models
│   ├── database/
│   │   ├── engine.py        # SQLAlchemy engine setup
│   │   ├── session.py       # Session management
│   │   └── migrations/      # Alembic migrations
│   ├── repositories/        # Data access layer
│   ├── services/            # Business logic
│   ├── workers/             # Background job workers
│   ├── schedulers/          # Job scheduling
│   ├── utils/               # Utilities
│   └── middleware/          # HTTP middleware
├── tests/
│   ├── unit/                # Unit tests
│   ├── integration/         # Integration tests
│   └── fixtures/            # Test fixtures
├── requirements.txt
├── .env.example
├── Dockerfile
└── docker-compose.yml
```

## Key Files

- **app/config.py**: Environment configuration using Pydantic Settings
- **app/main.py**: FastAPI app factory with middleware and exception handling
- **app/domain/models.py**: SQLAlchemy ORM models for all entities
- **app/dependencies.py**: Dependency injection and FastAPI Depends utilities
- **app/database/engine.py**: Database engine and session factory
- **alembic.ini**: Alembic configuration

## Database

### Models

The database includes:
- **users**: Authenticated users
- **organizations**: Tenant boundaries
- **organization_members**: User-organization mapping with roles
- **projects**: Groups queues within organizations
- **queues**: Logical execution lanes
- **retry_policies**: Retry configuration
- **jobs**: Job state and lifecycle
- **job_executions**: Execution history
- **workers**: Background worker processes
- **worker_heartbeats**: Worker health metrics
- **job_logs**: Structured job logs
- **scheduled_jobs**: Future job activations
- **dead_letter_queue**: Failed jobs

### Migrations

Migrations are managed with Alembic:

```bash
# Create a new migration
alembic revision --autogenerate -m "Description of changes"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

## API

The FastAPI application provides:

- **Health Check**: `GET /health`
- **Root**: `GET /`
- **OpenAPI Docs**: `/docs` (Swagger UI)
- **ReDoc**: `/redoc`

Routes will be added as features are implemented:
- Authentication: `/api/auth`
- Organizations: `/api/organizations`
- Projects: `/api/projects`
- Queues: `/api/queues`
- Jobs: `/api/jobs`
- Workers: `/api/workers`
- Executions: `/api/executions`
- Dead Letter Queue: `/api/dead-letter`

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app tests/

# Run specific test
pytest tests/unit/test_services/test_auth.py

# Run integration tests
pytest tests/integration/
```

## Configuration

Settings are loaded from environment variables using Pydantic Settings.

### Key Settings

- `DATABASE_URL`: PostgreSQL connection string
- `JWT_SECRET_KEY`: Secret for JWT encoding (change in production)
- `JWT_ALGORITHM`: JWT algorithm (default: HS256)
- `JWT_EXPIRATION_HOURS`: Token expiration time
- `API_HOST`: API server host (default: 0.0.0.0)
- `API_PORT`: API server port (default: 8000)
- `DEBUG`: Debug mode (default: true, set to false in production)
- `WORKER_NAME`: Worker process name
- `WORKER_POLL_INTERVAL_SECONDS`: Queue poll interval
- `WORKER_MAX_CONCURRENT_JOBS`: Max concurrent jobs per worker
- `SCHEDULER_ENABLED`: Enable scheduled jobs
- `SCHEDULER_POLL_INTERVAL_SECONDS`: Scheduler poll interval
- `LOG_LEVEL`: Logging level (default: INFO)

## Logging

The application uses structured JSON logging for production readiness.

Logs include:
- Timestamp (ISO format)
- Log level
- Logger name
- Message
- Module and function
- Line number
- Exception details if present

## Production Deployment

For production deployment:

1. Set `DEBUG=false`
2. Change `JWT_SECRET_KEY` to a strong random value
3. Use a reverse proxy (nginx/Traefik)
4. Enable HTTPS
5. Use a production WSGI server (gunicorn)
6. Set up proper monitoring and logging aggregation
7. Configure database backups
8. Use environment-specific `.env` files

Example production command:
```bash
gunicorn app.main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

## Troubleshooting

### Python path issues

If you see "ModuleNotFoundError: No module named 'app'", ensure you're running from the backend directory:

```bash
cd backend
python run_dev.py
```

### Database connection errors

Ensure PostgreSQL is running:

```bash
# Check status
docker-compose ps

# Start if not running
docker-compose up postgres -d

# Wait a few seconds for it to start
sleep 5
```

### Port already in use

If port 8000 is in use, either stop the other process or use a different port:

```bash
# Use different port
python run_dev.py --port 8001
```

### Import errors

Test the setup with:

```bash
python test_minimal.py
```

This will verify all imports work correctly and show any issues.

### Alembic migration errors

If migrations fail, ensure:

```bash
# Database is running
docker-compose up postgres -d

# .env file exists
cp .env.example .env

# Then try migration again
cd app/database/migrations
alembic upgrade head
cd ../../../
```

## Learning Resources

This project demonstrates:

- Clean Architecture
- Dependency Injection
- Repository Pattern
- Service Layer
- SQLAlchemy 2.0
- FastAPI best practices
- Async/await patterns
- Database transaction management
- Structured logging
- JWT authentication

## Next Steps

After Phase 4 setup is verified:

1. Implement authentication (Phase 5)
2. Implement organization and project management
3. Implement queue management
4. Implement job submission and lifecycle
5. Implement worker execution
6. Implement scheduling
7. Add comprehensive tests
8. Build dashboard UI
