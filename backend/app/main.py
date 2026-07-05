"""
FastAPI application factory.

Creates and configures the FastAPI application with middleware, routes, and event handlers.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.utils.logging import setup_logging, get_logger
from app.utils.errors import CodeityException

# Initialize logging
setup_logging()
logger = get_logger(__name__)


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.
    
    Returns:
        FastAPI: Configured FastAPI application instance.
    """
    app = FastAPI(
        title="Codity AI - Job Scheduling Platform",
        description="Production-inspired distributed job scheduling system",
        version="0.1.0",
        debug=settings.debug,
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Change in production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Health check endpoint
    @app.get("/health")
    async def health_check() -> dict:
        """Health check endpoint."""
        return {"status": "healthy"}

    # Root endpoint
    @app.get("/")
    async def root() -> dict:
        """Root endpoint with API information."""
        return {
            "message": "Codity AI Job Scheduling Platform",
            "version": "0.1.0",
            "docs": "/docs",
        }

    # Exception handler for custom CodeityException
    @app.exception_handler(CodeityException)
    async def codity_exception_handler(request, exc: CodeityException):
        """Handle custom Codity exceptions."""
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.code,
                "message": exc.message,
            },
        )

    # Startup event
    @app.on_event("startup")
    async def startup_event() -> None:
        """Run on application startup."""
        logger.info("Application starting up")

    # Shutdown event
    @app.on_event("shutdown")
    async def shutdown_event() -> None:
        """Run on application shutdown."""
        logger.info("Application shutting down")

    from app.api.routes import auth, organizations, projects, queues, jobs, workers, scheduler, executions, dead_letter  # local import to avoid startup cycles

    app.include_router(auth.router, prefix="/auth", tags=["auth"])
    app.include_router(organizations.router, prefix="/organizations", tags=["organizations"])
    app.include_router(projects.router, prefix="/projects", tags=["projects"])
    app.include_router(queues.router, prefix="/queues", tags=["queues"])
    app.include_router(jobs.router, prefix="/jobs", tags=["jobs"])
    app.include_router(workers.router, prefix="/workers", tags=["workers"])
    app.include_router(scheduler.router, prefix="/scheduler", tags=["scheduler"])
    app.include_router(executions.router, prefix="/executions", tags=["executions"])
    app.include_router(dead_letter.router, prefix="/dead-letter", tags=["dead-letter"])

    return app


app = create_app()
