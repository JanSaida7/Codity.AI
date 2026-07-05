# Phase 9 - Worker Engine Scaffolding & Claiming

## Goal

Implement the background worker processing architecture for the Distributed Job Scheduler. This includes:
- **Worker Registry**: Workers register their name, host, PID, and status.
- **Liveness Monitoring**: Heartbeats updating CPU/memory snapshots and active job loads.
- **Atomic Job Claiming**: Implementing a concurrency-safe claim query that selects pending jobs without duplicates.
- **Graceful Shutdown**: Intercepting termination signals and completing active tasks before exiting.

---

## Access Control Policy
- Workers interact with specific REST endpoints:
  - `POST /workers`: Register a new worker.
  - `POST /workers/{worker_id}/heartbeat`: Send worker heartbeat.
  - `POST /workers/{worker_id}/claim`: Claim a job atomically.
  - `POST /jobs/{job_id}/executions`: Start/complete execution records.
- These worker-facing endpoints require authentication but bypass organization RBAC checks if the worker is authenticated as a valid system agent. (For testing ease, workers authenticate with standard tokens or simple register identifiers).

---

## Atomic Claim Algorithm (`SELECT FOR UPDATE SKIP LOCKED`)

To prevent multiple workers from executing the same job concurrently:
1. Fetch all active (non-paused) queues in the project.
2. For each queue, check if current active job claims (status is `claimed` or `running`) are below the queue's `concurrency_limit`.
3. If yes, query the next available job:
   ```sql
   SELECT * FROM jobs 
   WHERE queue_id = :queue_id 
     AND status = 'queued' 
     AND available_at <= NOW()
   ORDER BY priority DESC, available_at ASC
   LIMIT 1
   FOR UPDATE SKIP LOCKED;
   ```
4. If a job is returned, atomically set:
   - `status = 'claimed'`
   - `claimed_by_worker_id = :worker_id`
   - `claimed_at = NOW()`
   - `attempts = attempts + 1`
5. Commit transaction and return the claimed job payload to the worker thread.

---

## Proposed REST API Endpoints

### Worker Registry & Monitoring
- `POST /workers`: Register a worker (returns worker UUID).
- `POST /workers/{worker_id}/heartbeat`: Update CPU/memory metrics and list active workloads.
- `GET /workers`: List active workers. (Admin/Owner only).
- `GET /workers/{worker_id}`: Retrieve details.

### Claim & Execution
- `POST /workers/{worker_id}/claim`: Request and atomically claim an eligible job from specific queues.
- `POST /jobs/{job_id}/executions/start`: Update job status to `running`, record start timestamp.
- `POST /jobs/{job_id}/executions/complete`: Mark job completed, write duration, and finalize execution record.
- `POST /jobs/{job_id}/executions/fail`: Record error exception trace, decrease retries, or redirect to Dead Letter Queue.

---

## File Layout

```text
backend/
├── app/
│   ├── api/
│   │   ├── routes/
│   │   │   └── workers.py          # [NEW] Endpoints for registry, claims, executions
│   │   └── schemas/
│   │       └── workers.py          # [NEW] Worker & Heartbeat schemas
│   ├── repositories/
│   │   └── worker_repository.py    # [NEW] DB queries for Workers, Heartbeats, Executions
│   ├── services/
│   │   └── worker_service.py       # [NEW] Business logic for registration, claims, executions
│   ├── dependencies.py             # [MODIFY] Register WorkerRepository and WorkerService DI
│   └── main.py                     # [MODIFY] Register workers.router in FastAPI app
└── tests/
    ├── unit/
    │   └── test_services/
    │       └── test_worker_service.py # [NEW] Unit tests for claims concurrency and register
    └── integration/
        └── test_workers_api.py     # [NEW] Integration tests for Worker endpoints
```

---

## Verification Plan

### Concurrency Simulation Tests
1. **Unit Tests**:
   - `test_worker_registration_and_heartbeat`
   - `test_atomic_claim_concurrency_safe`: Spawns multiple threads querying the claim service simultaneously to verify a job is only claimed by exactly one worker.
   - `test_concurrency_limit_enforced`: Verifies claiming blocks when active queue executions reach `concurrency_limit`.
