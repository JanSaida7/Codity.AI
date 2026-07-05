# Phase 2 - Database Design

## Goal

Design a normalized PostgreSQL schema that supports authentication, tenancy, queue management, job execution, retries, scheduling, dead letter handling, observability, and worker tracking.

## Design Principles

1. Normalize core entities
   - Keep identity, tenancy, queues, jobs, workers, and logs in separate tables.
   - Avoid duplicating data that can be derived from relationships.

2. Make job state explicit
   - Store lifecycle state in the jobs table.
   - Use related tables for executions, scheduling, logs, and dead letter records.

3. Optimize for claim and lookup paths
   - Add indexes on queue, status, scheduled time, priority, and worker lookup fields.
   - Make worker polling efficient.

4. Preserve auditability
   - Keep execution history and logs separate from the current job state.

## Tables

### 1. users

Purpose:
- Stores authenticated platform users.

Key columns:
- id: primary key
- email: unique login identifier
- password_hash: securely stored credential hash
- full_name: display name
- is_active: account status
- created_at, updated_at: audit timestamps

Relationships:
- One user can belong to many organizations through membership.
- One user can own or create many projects.

Constraints:
- Unique email
- Non-null password hash
- Active/inactive enforcement for login and API access

### 2. organizations

Purpose:
- Represents a tenant boundary.

Key columns:
- id: primary key
- name: organization name
- slug: URL-safe identifier
- owner_user_id: optional direct owner reference
- created_at, updated_at

Relationships:
- One organization has many projects.
- One organization has many members.

Constraints:
- Unique slug
- Optional owner_user_id foreign key to users

### 3. organization_members

Purpose:
- Maps users to organizations and supports role-based access control.

Key columns:
- id: primary key
- organization_id: foreign key to organizations
- user_id: foreign key to users
- role: member, admin, owner, or similar
- created_at

Relationships:
- Many-to-many bridge between users and organizations.

Constraints:
- Unique pair of organization_id and user_id
- Foreign keys with cascade delete when membership should not outlive the parent organization

Why this table matters:
- It avoids storing arrays of user IDs in the organizations table.
- It keeps access control normalized and queryable.

### 4. projects

Purpose:
- Groups queues and jobs within an organization.

Key columns:
- id: primary key
- organization_id: foreign key to organizations
- name: project name
- slug: project identifier unique within an organization
- created_by_user_id: foreign key to users
- created_at, updated_at

Relationships:
- One organization has many projects.
- One project has many queues.

Constraints:
- Unique organization_id and slug combination
- Non-null organization reference

### 5. retry_policies

Purpose:
- Stores reusable retry configuration.

Key columns:
- id: primary key
- queue_id: foreign key to queues
- retry_type: fixed, linear, or exponential
- max_attempts
- base_delay_seconds
- multiplier
- max_delay_seconds
- created_at, updated_at

Relationships:
- Usually one queue has one active retry policy.

Constraints:
- Non-negative delay values
- max_attempts greater than or equal to 0

Why separate it:
- Keeps retry logic configurable without duplicating policy fields on every job.

### 6. queues

Purpose:
- Logical execution lanes for jobs.

Key columns:
- id: primary key
- project_id: foreign key to projects
- name: queue name
- priority: relative ordering of queues
- concurrency_limit: max in-flight jobs for the queue
- is_paused: pause state
- retry_policy_id: foreign key to retry_policies
- created_at, updated_at

Relationships:
- One project has many queues.
- One queue has many jobs.

Constraints:
- Unique project_id and name combination
- Concurrency limit greater than 0
- Priority within a bounded range if desired

### 7. jobs

Purpose:
- Central state table for all job lifecycle transitions.

Key columns:
- id: primary key
- project_id: foreign key to projects
- queue_id: foreign key to queues
- created_by_user_id: optional foreign key to users
- job_type: business job identifier or task name
- payload: structured JSON data
- status: queued, scheduled, claimed, running, completed, failed, retrying, dead_lettered, canceled
- priority: job-level priority override
- scheduled_for: execution timestamp for delayed or scheduled jobs
- available_at: next time the job may be claimed
- attempts: number of attempts made
- max_attempts: cached or resolved retry ceiling
- claimed_by_worker_id: foreign key to workers
- claimed_at: timestamp of claim
- started_at: timestamp when execution began
- finished_at: timestamp when execution ended
- last_error: summary of the last failure
- idempotency_key: optional deduplication key
- created_at, updated_at

Relationships:
- One job belongs to one project and one queue.
- One job can have many execution records.
- One job can have many log entries.
- One job can eventually map to one dead letter entry if it exhausts retries.

Constraints:
- Foreign keys to project and queue
- Optional unique idempotency key per project or queue
- Status constrained to an allowed enum or validated string set
- attempts must be non-negative
- scheduled_for and available_at should be nullable when not needed

Why this table is central:
- It is the authoritative source of job lifecycle state.
- Workers should update this row atomically during claim and state transitions.

### 8. job_executions

Purpose:
- Stores one record per execution attempt.

Key columns:
- id: primary key
- job_id: foreign key to jobs
- worker_id: foreign key to workers
- attempt_number: execution attempt index
- status: started, succeeded, failed, retried
- started_at
- finished_at
- duration_ms
- error_message
- error_details
- created_at

Relationships:
- One job has many execution attempts.

Constraints:
- Unique job_id and attempt_number combination
- attempt_number greater than 0

Why separate from jobs:
- Job state captures the current truth.
- Executions capture historical attempts.

### 9. workers

Purpose:
- Stores worker process identity and status.

Key columns:
- id: primary key
- worker_name: human-readable or generated identifier
- host_name: machine or container host
- pid_or_instance_id: runtime identity
- status: active, idle, shutting_down, offline
- registered_at
- last_seen_at
- created_at, updated_at

Relationships:
- One worker can claim many jobs.
- One worker has many heartbeat records.

Constraints:
- Unique worker identity combination such as host plus process or instance id

### 10. worker_heartbeats

Purpose:
- Tracks liveness and health checks for workers.

Key columns:
- id: primary key
- worker_id: foreign key to workers
- heartbeat_at
- cpu_usage
- memory_usage
- active_job_count
- queue_snapshot
- created_at

Relationships:
- Many heartbeats belong to one worker.

Constraints:
- Worker foreign key should cascade delete if the worker record is removed

Why this table exists:
- It supports operational visibility without overloading the workers table with every heartbeat sample.

### 11. job_logs

Purpose:
- Stores structured logs for jobs and executions.

Key columns:
- id: primary key
- job_id: foreign key to jobs
- execution_id: optional foreign key to job_executions
- log_level: info, warning, error, debug
- message
- metadata: optional JSON payload
- created_at

Relationships:
- One job has many logs.

Constraints:
- Optional execution reference
- Index on job_id and created_at for fast log retrieval

### 12. scheduled_jobs

Purpose:
- Tracks future activation for delayed or cron-driven jobs.

Key columns:
- id: primary key
- job_id: foreign key to jobs
- schedule_type: delayed, scheduled, cron
- run_at: next run timestamp
- cron_expression: optional cron rule
- timezone: optional timezone for cron evaluation
- is_active
- created_at, updated_at

Relationships:
- Typically one scheduled job entry corresponds to one job.

Constraints:
- Unique job_id
- run_at required for delayed or scheduled jobs

Why separate from jobs:
- Keeps scheduling metadata distinct from execution state.
- Makes it easier for APScheduler or a scheduler service to process only time-based records.

### 13. dead_letter_queue

Purpose:
- Stores jobs that exhausted retries or were explicitly rejected as unrecoverable.

Key columns:
- id: primary key
- job_id: foreign key to jobs
- failed_at
- failure_reason
- failure_code
- payload_snapshot
- retry_count
- created_at

Relationships:
- One job can map to one dead letter record when terminal failure occurs.

Constraints:
- Unique job_id
- Failure reason required

Why separate from jobs:
- Keeps failed terminal state accessible without polluting the primary job table.
- Preserves a stable audit trail for operator review.

## Relationships Summary

1. users to organizations
   - Many-to-many through organization_members

2. organizations to projects
   - One-to-many

3. projects to queues
   - One-to-many

4. queues to retry_policies
   - Usually one-to-one or one-to-many depending on policy versioning needs

5. queues to jobs
   - One-to-many

6. jobs to job_executions
   - One-to-many

7. workers to job_executions
   - One-to-many

8. workers to worker_heartbeats
   - One-to-many

9. jobs to job_logs
   - One-to-many

10. jobs to scheduled_jobs
   - Usually one-to-one for active schedule metadata

11. jobs to dead_letter_queue
   - Usually one-to-one for terminal failure handling

## Primary Keys

Use surrogate integer or UUID primary keys depending on the implementation preference.

Recommended approach:
- UUIDs for externally visible entities if distributed creation is expected.
- Big integers if the design prioritizes simpler indexing and compact storage.

For this project, UUIDs are attractive because workers, API instances, and schedulers may create records concurrently without coordination.

## Foreign Keys

Foreign keys should enforce referential integrity across the core graph.

Recommended cascade behavior:
- users to organization_members: cascade delete membership records when a user is removed
- organizations to projects: cascade delete or restrict, depending on retention policy
- projects to queues: cascade delete if projects are removed
- queues to jobs: usually restrict or soft delete, depending on whether historical jobs must remain queryable
- jobs to executions, logs, scheduled_jobs, dead_letter_queue: cascade delete only if full job deletion is allowed; otherwise retain for audit

Production note:
- For most job systems, soft deletion or archival is safer than hard delete for jobs and execution history.

## Index Strategy

Indexes should support the most frequent access paths.

Recommended indexes:

1. jobs
   - queue_id, status, available_at
   - queue_id, priority, available_at
   - scheduled_for for delayed activation scans
   - idempotency_key if deduplication is required

2. job_executions
   - job_id, attempt_number unique index
   - worker_id, started_at for worker analytics

3. queues
   - project_id, name unique index
   - is_paused, priority for queue selection

4. workers
   - status, last_seen_at for health checks

5. worker_heartbeats
   - worker_id, heartbeat_at descending for latest heartbeat lookup

6. job_logs
   - job_id, created_at descending for timeline retrieval

7. scheduled_jobs
   - run_at for scheduler polling
   - job_id unique index

8. dead_letter_queue
   - failed_at descending for recent failure review

## Constraints

Constraints should prevent invalid states before they reach application logic.

Recommended constraints:
- Non-null identifiers and ownership references where required
- Unique email for users
- Unique organization slug and queue name within scope
- Allowed values for lifecycle status columns
- Positive or non-negative numeric values for attempts, delays, and concurrency
- Unique idempotency keys where deduplication is needed

## Normalization Notes

The schema follows at least third normal form for the core business entities.

Examples:
- Organization membership is stored in a separate join table instead of duplicating lists on users or organizations.
- Retry policy is separated from jobs so policy changes do not rewrite job history.
- Logs and executions are separated from jobs so the current state stays compact and historical data remains queryable.

This is a good balance because it minimizes redundancy while still keeping the write path practical.

## Performance Considerations

1. Claim queries must be index-friendly
   - Workers will query by queue, status, and availability time.
   - Those fields must be indexed together.

2. History tables will grow quickly
   - job_executions, job_logs, worker_heartbeats, and dead_letter_queue may become large.
   - Consider time-based partitioning later if volume grows.

3. Avoid hot row contention
   - Atomic job claiming should update only the specific claimed row.
   - Avoid writing to shared counters on every claim unless necessary.

4. Use append-only patterns for history
   - Append execution and log rows instead of updating them repeatedly.

5. Keep scheduler scans small
   - scheduled_jobs and jobs.available_at should be indexed for efficient polling.

## ER Diagram

```mermaid
erDiagram
    USERS ||--o{ ORGANIZATION_MEMBERS : belongs_to
    ORGANIZATIONS ||--o{ ORGANIZATION_MEMBERS : has
    USERS ||--o{ PROJECTS : creates
    ORGANIZATIONS ||--o{ PROJECTS : owns
    PROJECTS ||--o{ QUEUES : contains
    QUEUES ||--o{ RETRY_POLICIES : uses
    QUEUES ||--o{ JOBS : receives
    PROJECTS ||--o{ JOBS : owns
    JOBS ||--o{ JOB_EXECUTIONS : tracks
    WORKERS ||--o{ JOB_EXECUTIONS : performs
    WORKERS ||--o{ WORKER_HEARTBEATS : sends
    JOBS ||--o{ JOB_LOGS : writes
    JOBS ||--o| SCHEDULED_JOBS : may_have
    JOBS ||--o| DEAD_LETTER_QUEUE : may_end_in
    USERS ||--o{ JOBS : submits

    USERS {
        uuid id PK
        string email UK
        string password_hash
        string full_name
        boolean is_active
        datetime created_at
        datetime updated_at
    }

    ORGANIZATIONS {
        uuid id PK
        string name
        string slug UK
        uuid owner_user_id FK
        datetime created_at
        datetime updated_at
    }

    ORGANIZATION_MEMBERS {
        uuid id PK
        uuid organization_id FK
        uuid user_id FK
        string role
        datetime created_at
    }

    PROJECTS {
        uuid id PK
        uuid organization_id FK
        string name
        string slug
        uuid created_by_user_id FK
        datetime created_at
        datetime updated_at
    }

    QUEUES {
        uuid id PK
        uuid project_id FK
        string name
        int priority
        int concurrency_limit
        boolean is_paused
        uuid retry_policy_id FK
        datetime created_at
        datetime updated_at
    }

    RETRY_POLICIES {
        uuid id PK
        uuid queue_id FK
        string retry_type
        int max_attempts
        int base_delay_seconds
        float multiplier
        int max_delay_seconds
        datetime created_at
        datetime updated_at
    }

    JOBS {
        uuid id PK
        uuid project_id FK
        uuid queue_id FK
        uuid created_by_user_id FK
        string job_type
        json payload
        string status
        int priority
        datetime scheduled_for
        datetime available_at
        int attempts
        int max_attempts
        uuid claimed_by_worker_id FK
        datetime claimed_at
        datetime started_at
        datetime finished_at
        string last_error
        string idempotency_key
        datetime created_at
        datetime updated_at
    }

    JOB_EXECUTIONS {
        uuid id PK
        uuid job_id FK
        uuid worker_id FK
        int attempt_number
        string status
        datetime started_at
        datetime finished_at
        int duration_ms
        string error_message
        json error_details
        datetime created_at
    }

    WORKERS {
        uuid id PK
        string worker_name
        string host_name
        string pid_or_instance_id
        string status
        datetime registered_at
        datetime last_seen_at
        datetime created_at
        datetime updated_at
    }

    WORKER_HEARTBEATS {
        uuid id PK
        uuid worker_id FK
        datetime heartbeat_at
        float cpu_usage
        float memory_usage
        int active_job_count
        json queue_snapshot
        datetime created_at
    }

    JOB_LOGS {
        uuid id PK
        uuid job_id FK
        uuid execution_id FK
        string log_level
        string message
        json metadata
        datetime created_at
    }

    SCHEDULED_JOBS {
        uuid id PK
        uuid job_id FK
        string schedule_type
        datetime run_at
        string cron_expression
        string timezone
        boolean is_active
        datetime created_at
        datetime updated_at
    }

    DEAD_LETTER_QUEUE {
        uuid id PK
        uuid job_id FK
        datetime failed_at
        string failure_reason
        string failure_code
        json payload_snapshot
        int retry_count
        datetime created_at
    }
```

## Design Recommendation

For this project, use UUID primary keys, explicit foreign keys, and a status-driven jobs table with append-only history tables. That combination gives you strong concurrency safety, clean auditability, and enough flexibility to evolve the system later.

## Ready for Phase 3

This schema is ready to be translated into a codebase structure because the data model already defines the boundaries between authentication, tenancy, queues, jobs, workers, scheduling, and observability.