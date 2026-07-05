# Phase 7 - Queues

## Goal

Implement the Queue management layer of the Distributed Job Scheduler. This includes:
- **Queue CRUD**: Create, read, list, update, and delete execution lanes.
- **State Control**: Pausing and resuming queue polling execution.
- **Retry Policy Binding**: Linking and updating retry policies for queues.
- **Queue Statistics**: Querying real-time job counts by status (queued, running, completed, failed) within each queue.

---

## Access Control Policy
- **Read Operations (`GET`)**: Requires membership in the parent organization owning the project and queue.
- **Write Operations (`POST`, `PATCH`, `DELETE`)**: Requires either the `admin` or `owner` role in the parent organization.

---

## Proposed REST API Endpoints

- `POST /projects/{project_id}/queues`: Create a queue under a project. (Admin/Owner only).
- `GET /projects/{project_id}/queues`: List all queues under a project.
- `GET /queues/{queue_id}`: Get details of a specific queue.
- `PATCH /queues/{queue_id}`: Update queue details (priority, concurrency limits). (Admin/Owner only).
- `DELETE /queues/{queue_id}`: Delete a queue. (Admin/Owner only).
- `POST /queues/{queue_id}/pause`: Pause the queue. (Admin/Owner only).
- `POST /queues/{queue_id}/resume`: Resume the queue. (Admin/Owner only).
- `GET /queues/{queue_id}/stats`: Query job stats (counts of queued, claimed/running, completed, failed, and dead-letter jobs).
- `PUT /queues/{queue_id}/retry-policy`: Configure the retry policy for the queue. (Admin/Owner only).

---

## File Layout

```text
backend/
├── app/
│   ├── api/
│   │   ├── routes/
│   │   │   └── queues.py           # [NEW] Endpoints for queue CRUD & stats
│   │   └── schemas/
│   │       └── queues.py           # [NEW] Queue & RetryPolicy validation schemas
│   ├── repositories/
│   │   └── queue_repository.py     # [NEW] SQL queries for Queue and RetryPolicy
│   ├── services/
│   │   └── queue_service.py        # [NEW] Business logic, pause/resume, stats query
│   ├── dependencies.py             # [MODIFY] Register QueueRepository and QueueService DI
│   └── main.py                     # [MODIFY] Register queues.router in FastAPI app
└── tests/
    ├── unit/
    │   └── test_services/
    │       └── test_queue_service.py # [NEW] Unit tests for Queue logic and stats
    └── integration/
        └── test_queues_api.py      # [NEW] Integration tests for Queue endpoints
```

---

## Verification Plan

### Automated Tests
1. **Unit Tests**:
   - `test_create_queue_default_retry_policy`: Creates a queue and verifies a default retry policy is automatically generated.
   - `test_pause_resume_queue`: Pauses and resumes the queue state and checks database updates.
   - `test_queue_stats_aggregation`: Mocks job records of varying statuses and asserts stats counts map correctly.
2. **Integration Tests**:
   - Creates a project, calls `POST` to create queues, checks statistics, changes retry configurations, and tests pause/resume endpoints.

Run command:
```bash
pytest tests/unit/test_services/test_queue_service.py tests/integration/test_queues_api.py
```
