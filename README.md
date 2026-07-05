# Codity AI - Distributed Job Scheduling Platform

A production-inspired backend system demonstrating clean architecture, scalability, reliability, and production-ready engineering.

## 📁 Workspace Structure

```
Codity.AI/
├── docs/                          # Phase documentation
│   ├── phase-0-assignment-analysis.md
│   ├── phase-1-system-design.md
│   ├── phase-2-database-design.md
│   ├── phase-3-project-structure.md
│   ├── phase-4-project-setup.md
│   └── README.md                  # Documentation index
│
├── backend/                       # FastAPI application
│   ├── app/                       # Main application
│   │   ├── api/                   # HTTP routes and schemas
│   │   ├── domain/                # SQLAlchemy models
│   │   ├── database/              # Database and migrations
│   │   ├── repositories/          # Data access layer
│   │   ├── services/              # Business logic
│   │   ├── workers/               # Background workers
│   │   ├── schedulers/            # Job scheduling
│   │   ├── utils/                 # Utilities
│   │   └── middleware/            # HTTP middleware
│   │
│   ├── tests/                     # Test suite
│   │   ├── unit/                  # Unit tests
│   │   ├── integration/           # Integration tests
│   │   └── fixtures/              # Test fixtures
│   │
│   ├── setup.ps1                  # Windows setup script
│   ├── setup.sh                   # Linux/macOS setup script
│   ├── run_dev.py                 # Development server
│   ├── test_minimal.py            # Verification test
│   ├── verify_setup.py            # Setup verification
│   ├── requirements.txt           # Python dependencies
│   ├── .env.example               # Environment template
│   ├── Dockerfile                 # Container image
│   ├── docker-compose.yml         # Local dev stack
│   ├── alembic.ini                # Database migrations
│   └── README.md                  # Backend documentation
│
├── frontend/                      # React application (future)
│   └── [Coming in Phase 5+]
│
├── PHASE_4_COMPLETE.md            # Phase 4 completion summary
└── .gitignore                     # Git ignore rules
```

## 🚀 Quick Start

### Prerequisites
- Python 3.12+
- Docker
- Docker Compose

### Setup (One-time)

**Windows (PowerShell):**
```powershell
cd backend
.\setup.ps1
```

**Linux/macOS (Bash):**
```bash
cd backend
chmod +x setup.sh
./setup.sh
```

### Run Development Server
```bash
cd backend
python run_dev.py
```

API available at: http://localhost:8000

### Documentation
- [Project Overview](docs/README.md)
- [Phase 0: Assignment Analysis](docs/phase-0-assignment-analysis.md)
- [Phase 1: System Design](docs/phase-1-system-design.md)
- [Phase 2: Database Design](docs/phase-2-database-design.md)
- [Phase 3: Project Structure](docs/phase-3-project-structure.md)
- [Phase 4: Project Setup](docs/phase-4-project-setup.md)
- [Backend Setup Guide](backend/README.md)

## 📊 Project Status

### Completed
- ✅ Phase 0: Assignment Analysis
- ✅ Phase 1: System Design
- ✅ Phase 2: Database Design
- ✅ Phase 3: Project Structure
- ✅ Phase 4: Project Setup & Scaffolding

### In Progress
- 🔄 Phase 5: Authentication Module

### Planned
- Phase 5+: Organization, Projects, Queues
- Phase 6+: Job Management and Lifecycle
- Phase 7+: Worker Execution
- Phase 8+: Scheduling and Retry
- Phase 9+: Dashboard UI
- Phase 10+: Testing and Polish

## 🏗️ Architecture

### Layers
1. **API Layer** - FastAPI routes and schemas
2. **Service Layer** - Business logic and orchestration
3. **Repository Layer** - Data access abstraction
4. **Domain Layer** - SQLAlchemy ORM models
5. **Infrastructure** - Database, config, logging

### Key Components
- **FastAPI** - Modern async web framework
- **SQLAlchemy 2.0** - Powerful ORM with type hints
- **PostgreSQL** - Robust relational database
- **Alembic** - Database migration tool
- **Pydantic** - Data validation
- **JWT** - Token-based authentication
- **APScheduler** - Job scheduling

## 📚 Learning Path

1. **Read** the phase documentation to understand design decisions
2. **Verify** the setup with `python test_minimal.py`
3. **Explore** the code starting with `app/main.py`
4. **Understand** the data model in `app/domain/models.py`
5. **Study** the dependency injection in `app/dependencies.py`
6. **Extend** by implementing new features following the established patterns

## 🔧 Development Commands

### Setup and Verification
```bash
cd backend

# One-time setup
python setup.ps1          # Windows
./setup.sh               # Linux/macOS

# Verify imports
python test_minimal.py

# Full verification
python verify_setup.py
```

### Running the Application
```bash
cd backend

# Development server with hot reload
python run_dev.py

# Custom port
python run_dev.py --port 8001

# Using uvicorn directly
uvicorn app.main:app --reload
```

### Database Management
```bash
cd backend

# Generate migration from model changes
alembic revision --autogenerate -m "Description"

# Apply migrations
alembic upgrade head

# Rollback one step
alembic downgrade -1
```

### Testing
```bash
cd backend

# Run all tests
pytest

# Run with coverage
pytest --cov=app

# Run specific test
pytest tests/unit/test_services/

# Run integration tests
pytest tests/integration/
```

### Docker
```bash
cd backend

# Start entire stack
docker-compose up

# Start only PostgreSQL
docker-compose up postgres -d

# Stop services
docker-compose down

# View logs
docker-compose logs -f api
```

## 📋 Feature Checklist

### Phase 5: Authentication
- [ ] User registration endpoint
- [ ] Login endpoint
- [ ] JWT token validation
- [ ] Password change endpoint
- [ ] Unit tests
- [ ] Integration tests

### Phase 6: Organizations & Projects
- [ ] Organization CRUD
- [ ] Organization members and roles
- [ ] Project CRUD
- [ ] Tests

### Phase 7: Queues
- [ ] Queue CRUD
- [ ] Queue pause/resume
- [ ] Concurrency limits
- [ ] Queue statistics

### Phase 8: Jobs & Execution
- [ ] Job submission
- [ ] Job lifecycle tracking
- [ ] Execution history
- [ ] Retry logic

### Phase 9: Workers
- [ ] Worker registration
- [ ] Atomic job claiming
- [ ] Heartbeat tracking
- [ ] Graceful shutdown

### Phase 10: Scheduling
- [ ] Delayed jobs
- [ ] Scheduled jobs
- [ ] Cron jobs
- [ ] Dead letter queue

### Phase 11: Dashboard
- [ ] Project management UI
- [ ] Job monitoring
- [ ] Worker status
- [ ] Metrics and logs

## 🎯 Design Principles

1. **Clean Architecture** - Separation of concerns
2. **Production-Ready** - Error handling, logging, monitoring
3. **Testable** - Dependency injection, unit tests
4. **Scalable** - Connection pooling, async patterns
5. **Maintainable** - Clear naming, documentation
6. **Extensible** - Easy to add new features

## 📖 Key Files

### Application Core
- `app/main.py` - FastAPI factory and middleware
- `app/config.py` - Environment configuration
- `app/dependencies.py` - Dependency injection

### Data Layer
- `app/domain/models.py` - SQLAlchemy models
- `app/database/engine.py` - Database engine and pooling
- `app/repositories/` - Data access layer (when implemented)

### Business Logic
- `app/services/` - Service layer (when implemented)
- `app/workers/` - Background workers (when implemented)
- `app/schedulers/` - Job scheduling (when implemented)

### Infrastructure
- `app/utils/logging.py` - Structured logging
- `app/utils/security.py` - JWT and hashing
- `app/utils/errors.py` - Custom exceptions

## 🔐 Security Notes

- Change `JWT_SECRET_KEY` before production deployment
- Set `DEBUG=false` in production
- Use HTTPS with reverse proxy (nginx/Traefik)
- Implement rate limiting
- Use strong database credentials
- Regular security audits

## 📞 Support

Refer to [backend/README.md](backend/README.md) for:
- Setup troubleshooting
- Common issues
- Configuration details
- Deployment guidelines

## 📝 Notes

This project is built as an internship assignment to demonstrate:
- Production-quality backend engineering
- Clean architecture principles
- Scalable design patterns
- Comprehensive documentation
- Learning-focused implementation

The goal is not just to complete features, but to understand and apply best practices in distributed system design.

---

**Current Phase**: Phase 4 Complete ✅
**Next Phase**: Phase 5 - Authentication
**Status**: Ready for implementation
