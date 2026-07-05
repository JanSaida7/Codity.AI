# Phase 10 - Scheduler & Retry Execution Orchestration

## Goal

Implement the scheduler activation loop and failure/zombie recovery orchestration logic. This includes:
- **Scheduler Service**: Periodically enqueues scheduled, delayed, and cron-driven jobs when they become available.
- **Zombie Rescue Service**: Scans for dead workers (missing heartbeats) and rescues abandoned jobs by returning them to the queue (or moving them to the DLQ if retries are exhausted).
- **Scheduler Ticker / Background Thread Scaffolding**: Providing mock running capabilities or endpoints that trigger the execution.

---

## Ready Jobs Enqueueing Logic

1. Query all `Job` records where:
   - `status = 'scheduled'`
   - `available_at <= NOW()`
2. Update their status:
   - `status = 'queued'`
3. Commit and return the list of enqueued jobs.

---

## Zombie Recovery Logic

1. Identify workers whose status is `"active"` but `last_seen_at` is older than a specified timeout (e.g. 5 minutes).
2. For each dead worker:
   - Update worker `status = 'dead'`.
   - Query all jobs claimed by this worker where status is `"claimed"` or `"running"`.
   - For each job:
     - If `attempts < max_attempts`:
       - Reset status to `"queued"`.
       - Clear `claimed_by_worker_id`, `claimed_at`, and `started_at` to make it eligible for other workers.
     - Else:
       - Set status to `"failed"`.
       - Create `DeadLetterQueue` entry mapping the failure reason as `"Worker node crashed/offline"`.

---

## Proposed REST API Endpoints

Admin monitoring and trigger routes:
- `POST /scheduler/enqueue`: Trigger enqueue check manually (returns count of enqueued jobs).
- `POST /scheduler/rescue`: Trigger zombie check manually (returns count of rescued jobs).

---

## File Layout

```text
backend/
├── app/
│   ├── api/
│   │   ├── routes/
│   │   │   └── scheduler.py        # [NEW] Admin/trigger routes for scheduler & rescue actions
│   ├── services/
│   │   └── scheduler_service.py    # [NEW] Business logic for scheduled activation and zombie rescue
│   ├── dependencies.py             # [MODIFY] Register SchedulerService DI
│   └── main.py                     # [MODIFY] Register scheduler.router in FastAPI app
└── tests/
    ├── unit/
    │   └── test_services/
    │       └── test_scheduler_service.py # [NEW] Unit tests for ready enqueues and zombie rescues
    └── integration/
        └── test_scheduler_api.py   # [NEW] Integration tests checking triggers and state transitions
```

---

## Verification Plan

### Automated Tests
1. **Unit Tests**:
   - `test_enqueue_ready_jobs`: Verifies jobs transition from `scheduled` to `queued` at correct times.
   - `test_rescue_zombie_jobs`: Verifies dead worker jobs are returned to queue or moved to DLQ.
2. **Integration Tests**:
   - Call `/scheduler/enqueue` and `/scheduler/rescue` endpoints and verify database updates.
