# Phase 3 - Project Structure

## Goal

Design a modular, testable, and extensible folder structure that implements clean architecture, dependency injection, and clear service boundaries.

## Folder Structure

```
codity-ai/

├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                      # FastAPI application entry point
│   │   ├── config.py                    # Configuration and environment variables
│   │   ├── dependencies.py              # Dependency injection setup
│   │   │
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── routes/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── auth.py              # Authentication endpoints
│   │   │   │   ├── organizations.py     # Organization CRUD
│   │   │   │   ├── projects.py          # Project CRUD
│   │   │   │   ├── queues.py            # Queue CRUD and management
│   │   │   │   ├── jobs.py              # Job CRUD and submission
│   │   │   │   ├── workers.py           # Worker status and monitoring
│   │   │   │   ├── executions.py        # Execution history
│   │   │   │   └── dead_letter.py       # Dead letter queue inspection
│   │   │   │
│   │   │   └── schemas/
│   │   │       ├── __init__.py
│   │   │       ├── auth.py              # Auth request/response schemas
│   │   │       ├── organizations.py     # Organization schemas
│   │   │       ├── projects.py          # Project schemas
│   │   │       ├── queues.py            # Queue schemas
│   │   │       ├── jobs.py              # Job schemas
│   │   │       ├── workers.py           # Worker schemas
│   │   │       └── common.py            # Pagination, error responses
│   │   │
│   │   ├── domain/
│   │   │   ├── __init__.py
│   │   │   └── models.py                # SQLAlchemy ORM models
│   │   │
│   │   ├── database/
│   │   │   ├── __init__.py
│   │   │   ├── engine.py                # SQLAlchemy engine and session factory
│   │   │   ├── migrations/
│   │   │   │   ├── env.py               # Alembic environment
│   │   │   │   ├── script.py            # Alembic script utilities
│   │   │   │   └── versions/            # Migration files
│   │   │   └── session.py               # Session management
│   │   │
│   │   ├── repositories/
│   │   │   ├── __init__.py
│   │   │   ├── base.py                  # Base repository class
│   │   │   ├── user_repository.py
│   │   │   ├── organization_repository.py
│   │   │   ├── project_repository.py
│   │   │   ├── queue_repository.py
│   │   │   ├── job_repository.py
│   │   │   ├── execution_repository.py
│   │   │   ├── worker_repository.py
│   │   │   └── dead_letter_repository.py
│   │   │
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── auth_service.py          # Authentication and JWT
│   │   │   ├── organization_service.py  # Organization business logic
│   │   │   ├── project_service.py       # Project business logic
│   │   │   ├── queue_service.py         # Queue management logic
│   │   │   ├── job_service.py           # Job submission and lifecycle
│   │   │   ├── worker_service.py        # Worker claiming and execution
│   │   │   ├── scheduler_service.py     # Scheduled and delayed job handling
│   │   │   └── retry_service.py         # Retry policy evaluation
│   │   │
│   │   ├── workers/
│   │   │   ├── __init__.py
│   │   │   ├── job_worker.py            # Main worker process
│   │   │   ├── claim_service.py         # Atomic job claiming
│   │   │   ├── executor.py              # Task execution and error handling
│   │   │   └── heartbeat_service.py     # Worker health checks
│   │   │
│   │   ├── schedulers/
│   │   │   ├── __init__.py
│   │   │   └── job_scheduler.py         # APScheduler setup and hooks
│   │   │
│   │   ├── utils/
│   │   │   ├── __init__.py
│   │   │   ├── logging.py               # Structured logging setup
│   │   │   ├── security.py              # Password hashing, JWT utilities
│   │   │   ├── pagination.py            # Pagination helpers
│   │   │   └── errors.py                # Custom exceptions
│   │   │
│   │   └── middleware/
│   │       ├── __init__.py
│   │       └── auth_middleware.py       # JWT validation and user context
│   │
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── conftest.py                  # Pytest fixtures and configuration
│   │   ├── unit/
│   │   │   ├── test_services/
│   │   │   ├── test_repositories/
│   │   │   └── test_utils/
│   │   ├── integration/
│   │   │   ├── test_auth_flow.py
│   │   │   ├── test_job_lifecycle.py
│   │   │   ├── test_worker_claim.py
│   │   │   └── test_concurrency.py
│   │   └── fixtures/
│   │       ├── database.py              # Test database and fixtures
│   │       └── factories.py             # Factory Boy or similar
│   │
│   ├── .env.example                     # Example environment variables
│   ├── requirements.txt                 # Python dependencies
│   ├── Dockerfile                       # Container definition
│   └── docker-compose.yml               # Local development stack
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── hooks/
│   │   └── services/
│   ├── package.json
│   └── Dockerfile
│
└── docs/
    ├── README.md
    ├── phase-*.md
    └── architecture/
        ├── database-schema.md
        └── api-specifications.md
```

## Folder Responsibilities

### app/main.py
**Responsibility**: FastAPI application instantiation.

**Contains**:
- FastAPI() instance creation
- Middleware registration
- Route registration
- Startup and shutdown events
- Health check endpoint

**Why separate**: Keeps application bootstrapping clean and testable.

### app/config.py
**Responsibility**: Environment and configuration management.

**Contains**:
- Environment variable loading via Pydantic Settings
- Database connection strings
- JWT secret configuration
- API settings
- Worker settings

**Why separate**: Makes it easy to test with different configs and switch between dev/test/prod.

### app/dependencies.py
**Responsibility**: Dependency injection setup.

**Contains**:
- Database session factory
- Service factory functions
- Authentication dependency resolution
- Query parameter validators

**Why separate**: Central place to manage object lifecycles and wiring.

### app/api/routes/
**Responsibility**: HTTP request handlers.

**Contains**:
- FastAPI route definitions
- Request validation
- Response serialization
- Error handling for API-level concerns

**What it does NOT contain**: Business logic.

**Why separate by domain**: Each route file focuses on one resource (auth, queues, jobs, etc.), making it easy to locate and modify endpoints.

### app/api/schemas/
**Responsibility**: Request and response data models.

**Contains**:
- Pydantic models for validation
- Request body schemas
- Response schemas
- Pagination and error response models

**Why separate**: Decouples API contracts from database models and enables automatic OpenAPI documentation.

### app/domain/models.py
**Responsibility**: SQLAlchemy ORM models.

**Contains**:
- User, Organization, Project, Queue, Job, Worker models
- Relationships and constraints
- Column definitions

**Why single file**: For this project size, one models file keeps the schema visible and maintainable. Later, you can split by logical domain (e.g., models/users.py, models/jobs.py).

### app/database/
**Responsibility**: Database infrastructure.

**Contains**:
- SQLAlchemy engine configuration
- Session factory
- Alembic migration setup

**Why separate**: Keeps database concerns isolated from application logic.

### app/repositories/
**Responsibility**: Data access abstraction.

**Contains**:
- Query logic for each entity
- Methods like find_by_id, find_pending_jobs, claim_job, etc.
- Transaction management at the repository level

**Pattern**: Base repository class with CRUD scaffolding; specialized repositories add domain-specific queries.

**Why this layer**: Makes services cleaner because they call repository methods instead of writing SQLAlchemy code. Makes queries testable and reusable.

**Trade-off**: Some projects skip the repository layer if it feels too thin. Here it's worth it because claiming jobs and finding pending work are complex queries.

### app/services/
**Responsibility**: Business logic.

**Contains**:
- Orchestration logic
- Rule evaluation (retry policies, queue limits)
- State transitions (job lifecycle)
- Integration of multiple repositories

**Example**: job_service.py creates a job, enforces project/queue rules, initializes execution history, and may trigger scheduler updates.

**Why separate**: Services contain the rules that would be hard to test if embedded in routes.

### app/workers/
**Responsibility**: Background job execution process.

**Contains**:
- job_worker.py: main worker loop
- claim_service.py: atomic job claiming logic
- executor.py: task execution and error handling
- heartbeat_service.py: worker health reporting

**Why separate**: Worker code is substantially different from API code (infinite loops, asyncio patterns, no HTTP context). Keeping it isolated makes it easier to deploy as a separate process.

### app/schedulers/
**Responsibility**: Scheduled and delayed job activation.

**Contains**:
- APScheduler setup
- Hooks that convert scheduled records into queued jobs
- Cron expression evaluation

**Why separate**: Scheduling is a distinct concern that can run in the API process or as a separate daemon.

### app/utils/
**Responsibility**: Shared utilities.

**Contains**:
- logging.py: structured logging
- security.py: password hashing and JWT utilities
- pagination.py: offset/limit helpers
- errors.py: custom exceptions

**Why separate**: Prevents utility code from cluttering services.

### app/middleware/
**Responsibility**: Cross-cutting HTTP concerns.

**Contains**:
- JWT validation
- User context injection
- Request/response logging

**Why separate**: Middleware is FastAPI-specific plumbing that should not mix with business logic.

### tests/
**Responsibility**: Test suite.

**Structure**:
- `unit/`: Fast tests of services and repositories in isolation
- `integration/`: Full-stack tests of API routes with a real or in-memory database
- `fixtures/`: Shared test helpers (factories, database setup)

**Why separate by test type**: Unit tests give quick feedback during development; integration tests verify end-to-end behavior.

## Dependency Injection

The project uses FastAPI's dependency system plus a service factory pattern.

### How It Works

1. **Environment and Configuration**
   ```python
   # config.py
   class Settings(BaseSettings):
       database_url: str
       jwt_secret: str
   
   settings = Settings()
   ```

2. **Database Session**
   ```python
   # dependencies.py
   def get_db() -> Generator[Session, None, None]:
       session = SessionLocal()
       try:
           yield session
       finally:
           session.close()
   
   # Used in routes:
   # db: Session = Depends(get_db)
   ```

3. **Service Injection**
   ```python
   # dependencies.py
   def get_job_service(db: Session = Depends(get_db)) -> JobService:
       repository = JobRepository(db)
       return JobService(repository)
   
   # Used in routes:
   # job_service: JobService = Depends(get_job_service)
   ```

4. **Current User Injection**
   ```python
   # dependencies.py
   async def get_current_user(token: str = Depends(oauth2_scheme)) -> User:
       # Decode JWT, look up user
       ...
   
   # Used in routes:
   # current_user: User = Depends(get_current_user)
   ```

### Benefits

- **Testability**: Inject mock repositories or services in tests
- **Loose coupling**: Route handlers don't instantiate services
- **Lifecycle management**: FastAPI manages session lifecycle automatically
- **Configuration**: Settings are resolved once at startup

## Service Layer Architecture

The service layer owns business rules and orchestration.

### Characteristics

1. **Thin Routes**
   - Validate input
   - Call a service method
   - Return response

2. **Rich Services**
   - Implement business rules
   - Coordinate multiple repositories
   - Manage transactions
   - Raise domain-specific exceptions

3. **Example: JobService.create_job()**
   ```
   1. Validate the project and queue exist
   2. Resolve retry policy from queue
   3. Determine initial job state
   4. Create the job record
   5. If scheduled, create scheduled_jobs entry
   6. Trigger scheduler update if needed
   7. Return created job
   ```

### Service Boundaries

- **AuthService**: Authentication, JWT, user registration
- **OrganizationService**: Org CRUD, membership management
- **ProjectService**: Project CRUD within organizations
- **QueueService**: Queue CRUD, pause/resume, statistics
- **JobService**: Job submission, state queries, cancellation
- **WorkerService**: Worker registration, status updates
- **RetryService**: Retry policy evaluation, exponential backoff calculation
- **SchedulerService**: Scheduled job activation

Each service owns one logical domain and depends on repositories, not on other services directly (to avoid circular dependencies).

## Module Responsibilities Summary

| Module | Responsibility | Key Classes |
|--------|----------------|-------------|
| api/routes | HTTP handlers | JobRouter, QueueRouter |
| api/schemas | Data validation | JobCreate, JobResponse |
| domain/models | ORM entities | Job, Queue, Worker |
| repositories | Query abstraction | JobRepository, QueueRepository |
| services | Business logic | JobService, QueueService |
| workers | Background execution | JobWorker, ClaimService |
| schedulers | Delayed/cron jobs | JobScheduler |
| utils | Shared code | logging, security, pagination |
| middleware | HTTP concerns | auth_middleware |
| tests | Verification | unit, integration tests |

## Design Philosophy

1. **Separation of Concerns**
   - Routes handle HTTP, services handle logic, repositories handle queries

2. **Testability**
   - Every service is testable in isolation
   - Every repository is testable with a test database

3. **Scalability**
   - The worker code can run in separate processes
   - The scheduler can run in a separate service
   - The API is stateless and can be replicated

4. **Maintainability**
   - Clear module boundaries
   - Single responsibility per module
   - Easy to locate and modify features

5. **Extensibility**
   - New routes add new endpoints
   - New services add new business logic
   - New repositories add new queries without refactoring existing code

## Ready for Phase 4

The folder structure and module layout are now defined. The next step is to generate the actual FastAPI scaffolding, database configuration, SQLAlchemy setup, and Alembic migrations so the project skeleton is ready for feature implementation.
