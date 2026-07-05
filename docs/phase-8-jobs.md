# Phase 8 - Jobs API

## Goal

Implement the Jobs creation, query, and management endpoints for the Distributed Job Scheduler. This includes:
- **Immediate Jobs**: Added to queue for immediate execution.
- **Delayed & Scheduled Jobs**: Scheduled to become available at a future date/time.
- **Recurring Jobs (Cron)**: resubmitting/triggering according to standard 5-field cron specifications.
- **Batch Jobs**: Bulk creation of jobs in a single request.
- **Job Status Query & Listing**: Searching jobs with filters (status, queue, type) and pagination.
- **Cancellation**: Canceling pending (`queued` or `scheduled`) jobs.

---

## Access Control Policy
- **Read Operations (`GET`)**: Requires membership in the parent organization.
- **Write Operations (`POST`, `/cancel`)**: Requires either the `admin` or `owner` role in the parent organization.

---

## Recurring Cron Logic
- We will install and utilize the `croniter` library to validate cron expressions and calculate future activation timestamps.
- When a recurring job is created:
  1. A `Job` record is saved with status `"scheduled"`.
  2. A `ScheduledJob` record is saved with `schedule_type="cron"`, `cron_expression`, and `run_at` set to the first cron activation timestamp.
  3. The `Job.available_at` column is set to match `run_at`.
- Rescheduling logic (triggered after a cron execution completes) will update the `ScheduledJob.run_at` and `Job.available_at` to the next cron timestamp, reset `attempts = 0`, and set `status = "scheduled"`.

---

## Proposed REST API Endpoints

- `POST /projects/{project_id}/queues/{queue_id}/jobs`: Create a single job (immediate, delayed, scheduled, or cron).
- `POST /projects/{project_id}/queues/{queue_id}/jobs/batch`: Bulk create a batch of jobs in a single request.
- `GET /jobs/{job_id}`: Retrieve full details of a specific job (including scheduled information and executions history).
- `GET /projects/{project_id}/jobs`: List/search jobs in a project with filtering (`status`, `queue_id`, `job_type`) and pagination.
- `POST /jobs/{job_id}/cancel`: Cancel a pending (`queued` or `scheduled`) job.

---

## File Layout

```text
backend/
├── app/
│   ├── api/
│   │   ├── routes/
│   │   │   └── jobs.py             # [NEW] Endpoints for job CRUD & batch actions
│   │   └── schemas/
│   │       └── jobs.py             # [NEW] Job validation schemas
│   ├── repositories/
│   │   └── job_repository.py       # [NEW] SQL queries for Job, ScheduledJob, JobExecution
│   ├── services/
│   │   └── job_service.py          # [NEW] Business logic, cron parsing, batch creation
│   ├── dependencies.py             # [MODIFY] Register JobRepository and JobService DI
│   └── main.py                     # [MODIFY] Register jobs.router in FastAPI app
├── requirements.txt                # [MODIFY] Add croniter>=2.0.0
└── tests/
    ├── unit/
    │   └── test_services/
    │       └── test_job_service.py # [NEW] Unit tests for Job types, cron, cancel
    └── integration/
        └── test_jobs_api.py        # [NEW] Integration tests for Job endpoints
```

---

## Verification Plan

### Automated Tests
1. **Unit Tests**:
   - `test_create_immediate_job`: Status is `queued`, `available_at` is close to current time.
   - `test_create_delayed_job`: Status is `scheduled`, calculates delay correct timestamp.
   - `test_create_cron_job`: Validates cron expression format, calculates correct first activation.
   - `test_create_cron_job_invalid`: Rejects malformed cron expressions.
   - `test_cancel_job_success`: Changes status to `"cancelled"`.
2. **Integration Tests**:
   - End-to-end integration check creating immediate/cron jobs, calling batch insert, and listing jobs.

Run command:
```bash
pytest tests/unit/test_services/test_job_service.py tests/integration/test_jobs_api.py
```
