# Phase 11 - Observability (Workers, Executions & DLQ endpoints)

## Goal

Implement the observability and manual operations layer for the Distributed Job Scheduler. This includes:
- **Workers Inspections**: Endpoints to list registered worker processes and retrieve their metrics/heartbeat state.
- **Execution History logs**: Queries to retrieve execution attempts list for a specific job or all jobs within a project tenancy boundary.
- **Dead Letter Queue (DLQ) Management**: Endpoints to list permanently failed jobs, manually resubmit/retry them, or purge them from the queue.

---

## Tenancy and Access Controls

- **Workers Listing**: Open to any authenticated tenant member for dashboard visualization.
- **Executions & DLQ Readings (`GET`)**: Requires organization membership for the associated project.
- **DLQ Mutations (`POST /retry`, `DELETE`)**: Requires either the `admin` or `owner` role in the parent organization.

---

## DLQ Operations Logic

### 1. Manual Resubmit/Retry
- Locate `DeadLetterQueue` record.
- Verify user write permissions for the project.
- Reset the associated job parameters:
  - `status = 'queued'`
  - `attempts = 0`
  - `available_at = NOW()`
- Delete the `DeadLetterQueue` record to remove it from the DLQ inspect view.
- Commit transaction and return updated job.

### 2. Purge DLQ record
- Locate `DeadLetterQueue` record.
- Verify user write permissions for the project.
- Delete the `DeadLetterQueue` record.
- Commit transaction.

---

## Proposed REST API Endpoints

### Workers
- `GET /workers`: List all registered workers.
- `GET /workers/{worker_id}`: Retrieve metadata details of a worker.

### Executions
- `GET /executions/jobs/{job_id}`: Get execution records for a specific job.
- `GET /executions/projects/{project_id}`: Get execution records for all jobs in a project.

### Dead Letter Queue (DLQ)
- `GET /dead-letter/projects/{project_id}`: List all jobs in DLQ for a project.
- `POST /dead-letter/{dlq_id}/retry`: Manually re-enqueue a dead-lettered job.
- `DELETE /dead-letter/{dlq_id}`: Purge a job from the DLQ views.

---

## File Layout

```text
backend/
├── app/
│   ├── api/
│   │   ├── routes/
│   │   │   ├── executions.py       # [NEW] Endpoints for retrieving execution history logs
│   │   │   └── dead_letter.py      # [NEW] Endpoints for DLQ listing, retrying, and purging
│   │   └── schemas/
│   │       └── dead_letter.py      # [NEW] DLQ inspection response validation schemas
│   ├── services/
│   │   └── worker_service.py       # [MODIFY] Add listing and detail getters
│   ├── dependencies.py             # [MODIFY] Register new router hooks
│   └── main.py                     # [MODIFY] Register executions & dead_letter routers
└── tests/
    ├── unit/
    │   └── test_services/
    │       └── test_dlq_service.py # [NEW] Unit tests for DLQ manual retries and purges
    └── integration/
        └── test_observability_api.py # [NEW] Integration tests for executions & DLQ endpoints
```

---

## Verification Plan

### Automated Tests
Run the entire test suite including the new tests:
```bash
pytest
```
