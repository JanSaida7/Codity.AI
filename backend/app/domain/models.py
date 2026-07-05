"""
SQLAlchemy ORM models for the application.

Defines all database models representing users, organizations, projects, queues,
jobs, workers, executions, and related entities.
"""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import (
    Column,
    String,
    Integer,
    Boolean,
    DateTime,
    ForeignKey,
    Text,
    JSON,
    UniqueConstraint,
    Index,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class User(Base):
    """
    User account model.
    
    Represents authenticated users of the platform.
    """

    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255))
    is_active = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    organizations = relationship("Organization", back_populates="owner")
    organization_members = relationship("OrganizationMember", back_populates="user")
    projects = relationship("Project", back_populates="created_by")
    jobs = relationship("Job", back_populates="created_by")

    __table_args__ = (
        Index("idx_user_email_active", "email", "is_active"),
    )


class Organization(Base):
    """
    Organization (tenant) model.
    
    Represents a tenant boundary in the system.
    """

    __tablename__ = "organizations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(255), nullable=False)
    slug = Column(String(255), unique=True, nullable=False, index=True)
    owner_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    owner = relationship("User", back_populates="organizations")
    projects = relationship("Project", back_populates="organization", cascade="all, delete-orphan")
    members = relationship("OrganizationMember", back_populates="organization", cascade="all, delete-orphan")


class OrganizationMember(Base):
    """
    Organization membership model.
    
    Maps users to organizations with role-based access control.
    """

    __tablename__ = "organization_members"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    role = Column(String(50), default="member", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    organization = relationship("Organization", back_populates="members")
    user = relationship("User", back_populates="organization_members")

    __table_args__ = (
        UniqueConstraint("organization_id", "user_id", name="uq_org_member_user"),
        Index("idx_org_members_org_user", "organization_id", "user_id"),
    )


class Project(Base):
    """
    Project model.
    
    Groups queues and jobs within an organization.
    """

    __tablename__ = "projects"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False)
    name = Column(String(255), nullable=False)
    slug = Column(String(255), nullable=False)
    created_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    organization = relationship("Organization", back_populates="projects")
    created_by = relationship("User", back_populates="projects")
    queues = relationship("Queue", back_populates="project", cascade="all, delete-orphan")
    jobs = relationship("Job", back_populates="project", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("organization_id", "slug", name="uq_project_org_slug"),
        Index("idx_project_org_slug", "organization_id", "slug"),
    )


class RetryPolicy(Base):
    """
    Retry policy model.
    
    Configures retry behavior for jobs in a queue.
    """

    __tablename__ = "retry_policies"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    queue_id = Column(UUID(as_uuid=True), ForeignKey("queues.id"), nullable=False)
    retry_type = Column(String(50), nullable=False)  # fixed, linear, exponential
    max_attempts = Column(Integer, default=3, nullable=False)
    base_delay_seconds = Column(Integer, default=60, nullable=False)
    multiplier = Column(Integer, default=2, nullable=False)
    max_delay_seconds = Column(Integer, default=3600, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    queue = relationship("Queue", foreign_keys=[queue_id])


class Queue(Base):
    """
    Queue model.
    
    Logical execution lanes for jobs.
    """

    __tablename__ = "queues"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    name = Column(String(255), nullable=False)
    priority = Column(Integer, default=0, nullable=False)
    concurrency_limit = Column(Integer, default=10, nullable=False)
    is_paused = Column(Boolean, default=False, nullable=False)
    retry_policy_id = Column(UUID(as_uuid=True), ForeignKey("retry_policies.id"))
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    project = relationship("Project", back_populates="queues")
    retry_policy = relationship("RetryPolicy", uselist=False, foreign_keys=[retry_policy_id])
    jobs = relationship("Job", back_populates="queue", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("project_id", "name", name="uq_queue_project_name"),
        Index("idx_queue_project_name", "project_id", "name"),
    )


class Job(Base):
    """
    Job model.
    
    Central state table for all jobs and their lifecycle.
    """

    __tablename__ = "jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    queue_id = Column(UUID(as_uuid=True), ForeignKey("queues.id"), nullable=False)
    created_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    job_type = Column(String(255), nullable=False)
    payload = Column(JSON, nullable=False, default={})
    status = Column(String(50), nullable=False, default="queued", index=True)
    priority = Column(Integer, default=0, nullable=False)
    scheduled_for = Column(DateTime)
    available_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    attempts = Column(Integer, default=0, nullable=False)
    max_attempts = Column(Integer, default=3, nullable=False)
    claimed_by_worker_id = Column(UUID(as_uuid=True), ForeignKey("workers.id"))
    claimed_at = Column(DateTime)
    started_at = Column(DateTime)
    finished_at = Column(DateTime)
    last_error = Column(Text)
    idempotency_key = Column(String(255), index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    project = relationship("Project", back_populates="jobs")
    queue = relationship("Queue", back_populates="jobs")
    created_by = relationship("User", back_populates="jobs")
    claimed_by_worker = relationship("Worker", back_populates="claimed_jobs")
    executions = relationship("JobExecution", back_populates="job", cascade="all, delete-orphan")
    logs = relationship("JobLog", back_populates="job", cascade="all, delete-orphan")
    scheduled_job = relationship("ScheduledJob", back_populates="job", uselist=False, cascade="all, delete-orphan")
    dead_letter = relationship("DeadLetterQueue", back_populates="job", uselist=False, cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_job_queue_status_available", "queue_id", "status", "available_at"),
        Index("idx_job_idempotency_key", "idempotency_key"),
        Index("idx_job_status", "status"),
    )


class JobExecution(Base):
    """
    Job execution model.
    
    Stores one record per execution attempt of a job.
    """

    __tablename__ = "job_executions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    job_id = Column(UUID(as_uuid=True), ForeignKey("jobs.id"), nullable=False)
    worker_id = Column(UUID(as_uuid=True), ForeignKey("workers.id"))
    attempt_number = Column(Integer, nullable=False)
    status = Column(String(50), nullable=False)  # started, succeeded, failed, retried
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    finished_at = Column(DateTime)
    duration_ms = Column(Integer)
    error_message = Column(Text)
    error_details = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    job = relationship("Job", back_populates="executions")
    worker = relationship("Worker", back_populates="executions")
    logs = relationship("JobLog", back_populates="execution", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("job_id", "attempt_number", name="uq_execution_job_attempt"),
        Index("idx_execution_job_attempt", "job_id", "attempt_number"),
        Index("idx_execution_worker_started", "worker_id", "started_at"),
    )


class Worker(Base):
    """
    Worker model.
    
    Represents a background worker process.
    """

    __tablename__ = "workers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    worker_name = Column(String(255), nullable=False, index=True)
    host_name = Column(String(255), nullable=False)
    pid_or_instance_id = Column(String(255), nullable=False)
    status = Column(String(50), default="active", nullable=False, index=True)
    registered_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_seen_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    claimed_jobs = relationship("Job", back_populates="claimed_by_worker")
    executions = relationship("JobExecution", back_populates="worker", cascade="all, delete-orphan")
    heartbeats = relationship("WorkerHeartbeat", back_populates="worker", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_worker_status_last_seen", "status", "last_seen_at"),
    )


class WorkerHeartbeat(Base):
    """
    Worker heartbeat model.
    
    Tracks liveness and health metrics for workers.
    """

    __tablename__ = "worker_heartbeats"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    worker_id = Column(UUID(as_uuid=True), ForeignKey("workers.id"), nullable=False)
    heartbeat_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    cpu_usage = Column(Integer)
    memory_usage = Column(Integer)
    active_job_count = Column(Integer, default=0)
    queue_snapshot = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    worker = relationship("Worker", back_populates="heartbeats")

    __table_args__ = (
        Index("idx_heartbeat_worker_at", "worker_id", "heartbeat_at"),
    )


class JobLog(Base):
    """
    Job log model.
    
    Stores structured logs for jobs and executions.
    """

    __tablename__ = "job_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    job_id = Column(UUID(as_uuid=True), ForeignKey("jobs.id"), nullable=False)
    execution_id = Column(UUID(as_uuid=True), ForeignKey("job_executions.id"))
    log_level = Column(String(50), nullable=False)  # info, warning, error, debug
    message = Column(Text, nullable=False)
    log_metadata = Column("metadata", JSON)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    job = relationship("Job", back_populates="logs")
    execution = relationship("JobExecution", back_populates="logs")

    __table_args__ = (
        Index("idx_log_job_created", "job_id", "created_at"),
    )


class ScheduledJob(Base):
    """
    Scheduled job model.
    
    Tracks future activation for delayed or cron-driven jobs.
    """

    __tablename__ = "scheduled_jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    job_id = Column(UUID(as_uuid=True), ForeignKey("jobs.id"), nullable=False, unique=True)
    schedule_type = Column(String(50), nullable=False)  # delayed, scheduled, cron
    run_at = Column(DateTime, nullable=False, index=True)
    cron_expression = Column(String(255))
    timezone = Column(String(50))
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    job = relationship("Job", back_populates="scheduled_job")

    __table_args__ = (
        Index("idx_scheduled_job_run_at", "run_at", "is_active"),
    )


class DeadLetterQueue(Base):
    """
    Dead letter queue model.
    
    Stores jobs that failed permanently after exhausting retries.
    """

    __tablename__ = "dead_letter_queue"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    job_id = Column(UUID(as_uuid=True), ForeignKey("jobs.id"), nullable=False, unique=True)
    failed_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    failure_reason = Column(Text, nullable=False)
    failure_code = Column(String(50))
    payload_snapshot = Column(JSON)
    retry_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    job = relationship("Job", back_populates="dead_letter")

    __table_args__ = (
        Index("idx_dlq_failed_at", "failed_at"),
    )
