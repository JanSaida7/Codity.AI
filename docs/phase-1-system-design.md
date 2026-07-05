# Phase 1 - System Design

## Goal

Design a production-inspired backend architecture for a distributed job scheduling platform that is clean, scalable, and safe under concurrent worker execution.

## Architecture Overview

The system is split into five logical layers:

1. API layer
   - FastAPI receives HTTP requests from users and the dashboard.
   - Handles authentication, validation, and request routing.

2. Application layer
   - Contains use-case logic for creating jobs, claiming jobs, retrying jobs, and managing queues.
   - Coordinates transactions and business rules.

3. Domain and persistence layer
   - SQLAlchemy models represent users, queues, jobs, executions, workers, and logs.
   - PostgreSQL stores the source of truth for job state.

4. Worker execution layer
   - Worker processes poll queues, atomically claim jobs, execute tasks, and persist execution history.
   - Heartbeats and failure handling keep worker state observable and recoverable.

5. Scheduling and orchestration layer
   - APScheduler handles delayed, scheduled, and cron-based enqueueing.
   - The database remains the authoritative state machine for job lifecycle transitions.

## Why This Architecture

This is a practical production-style split because it separates request handling from business logic and from asynchronous execution. That makes it easier to test, safer to scale, and much simpler to evolve into a multi-worker distributed system.

## Key Components

### 1. FastAPI App
- Exposes REST endpoints.
- Validates input using Pydantic schemas.
- Produces OpenAPI documentation automatically.

### 2. Service Layer
- Implements business rules.
- Keeps route handlers thin.
- Owns orchestration such as queue selection, retry policy calculation, and job state transitions.

### 3. Repository or Data Access Layer
- Encapsulates database access where it meaningfully improves clarity.
- Prevents SQLAlchemy details from leaking into routes or worker logic.

### 4. Worker Service
- Runs independently from the API.
- Claims jobs atomically.
- Executes jobs asynchronously.
- Updates executions, logs, and final job states.

### 5. Scheduler
- Inserts jobs into scheduled or delayed states.
- Converts time-based or cron-based intent into executable jobs.

### 6. Dashboard
- Reads projects, queues, jobs, workers, metrics, and logs.
- Visualizes throughput, health, and dead letter queue activity.

## Request Flow

1. A client sends a request to create a job.
2. FastAPI validates authentication and payload shape.
3. The service layer resolves project, queue, and retry policy rules.
4. The job is persisted in PostgreSQL with the correct lifecycle state.
5. If the job is immediate, it becomes eligible for worker claiming.
6. If delayed or scheduled, it is stored for later activation.
7. The API returns a job identifier and current status.

## Worker Flow

1. A worker polls one or more queues.
2. The worker starts a transaction and atomically claims an eligible job.
3. The job state changes from queued or scheduled to claimed.
4. The worker marks the job as running and writes an execution record.
5. The task is executed asynchronously.
6. On success, the job becomes completed.
7. On failure, the retry policy is evaluated.
8. If retries remain, the job is rescheduled.
9. If retries are exhausted, the job moves to the dead letter queue.

## Data Flow

1. API requests write authoritative state into PostgreSQL.
2. Workers read pending jobs from PostgreSQL and write execution results back.
3. Scheduler jobs update job availability timestamps and lifecycle states.
4. Logs, metrics, and heartbeats are persisted for observability.
5. The dashboard reads the same database-backed state to display system health.

## Concurrency Strategy

The critical design requirement is preventing duplicate execution. That means job claiming must be atomic.

Recommended approach:
- Use a database transaction for claim operations.
- Select jobs with row-level locking where supported.
- Transition job status inside the same transaction that claims the job.
- Record worker identity and claim timestamp immediately.
- Make retries idempotent so repeated attempts do not create inconsistent state.

This is safer than relying on in-memory locks because multiple workers or multiple API instances can run at once.

## Technology Choices

### FastAPI
- Good fit for typed request validation, async support, and automatic OpenAPI generation.
- Very efficient for API-first backends.

### SQLAlchemy 2.0
- Mature ORM with explicit transaction control.
- Works well for clear persistence boundaries.

### PostgreSQL
- Strong consistency and transactional guarantees.
- Excellent indexing, locking, and JSON support if needed later.

### Alembic
- Database migrations are essential for evolving job schemas safely.

### APScheduler
- Suitable for in-process scheduling in the early version.
- Can later be replaced or complemented by a dedicated scheduler service.

### asyncio
- Useful for concurrent worker execution and I/O-bound task orchestration.

### Docker
- Keeps the local development and deployment environment reproducible.

## Architecture Diagram

```mermaid
flowchart LR
    Client[API Client / Dashboard] --> API[FastAPI API Layer]
    API --> Auth[Auth and Validation]
    API --> App[Application Service Layer]
    App --> DB[(PostgreSQL)]
    App --> Scheduler[APScheduler]
    Scheduler --> DB
    Worker[Worker Service] --> DB
    Worker --> Exec[Async Job Execution]
    Exec --> DB
    DB --> Dashboard[Metrics / Logs / UI Reads]
```

## Sequence Diagram: Job Submission

```mermaid
sequenceDiagram
    autonumber
    participant C as Client
    participant A as FastAPI
    participant S as Job Service
    participant D as PostgreSQL

    C->>A: POST /jobs
    A->>A: Validate JWT and payload
    A->>S: create_job(request)
    S->>D: Insert job record
    D-->>S: Job ID and state
    S-->>A: Job response
    A-->>C: 201 Created
```

## Sequence Diagram: Worker Claim and Execute

```mermaid
sequenceDiagram
    autonumber
    participant W as Worker
    participant D as PostgreSQL
    participant E as Execution Logic

    W->>D: Begin transaction
    W->>D: Claim eligible job atomically
    D-->>W: Claimed job
    W->>D: Persist running execution record
    W->>E: Execute job
    E-->>W: Success or failure
    W->>D: Update job state and execution history
    W->>D: Commit transaction
```

## Design Trade-offs

1. In-process scheduler versus separate scheduler service
   - In-process is simpler for the internship assignment.
   - A separate scheduler is more scalable later.

2. Repository pattern versus direct session usage
   - Repository abstraction helps when query logic grows.
   - If it stays too thin, it can add unnecessary indirection.

3. Database-backed queue versus message broker
   - Database-backed design is easier to deliver and reason about.
   - A broker like RabbitMQ would scale better for certain workloads, but adds infrastructure complexity.

## Next Phase Readiness

This design is ready to move to Phase 2 because it already defines the main moving parts, the job lifecycle, and the concurrency model. The next step is to convert this architecture into a normalized PostgreSQL schema with clear keys, indexes, and constraints.