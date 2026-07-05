"""
Structured logging configuration.

Sets up Python logging with structured output suitable for production environments.
"""

import logging
import json
from typing import Any
from datetime import datetime

from app.config import settings


class JSONFormatter(logging.Formatter):
    """
    Formats log records as JSON for structured logging.
    
    Useful for parsing logs in production and integrating with log aggregation services.
    """

    def format(self, record: logging.LogRecord) -> str:
        """
        Format a log record as JSON.
        
        Args:
            record: The log record to format.
            
        Returns:
            str: JSON string representation of the log.
        """
        log_obj = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        if record.exc_info:
            log_obj["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_obj)


def setup_logging() -> None:
    """
    Configure logging for the application.
    
    Sets up structured logging with JSON output for production readiness.
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.log_level))

    # Console handler with JSON formatting
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(JSONFormatter())
    root_logger.addHandler(console_handler)

    # Suppress noisy loggers
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.pool").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance for a module.
    
    Args:
        name: The name of the logger (usually __name__).
        
    Returns:
        logging.Logger: A logger instance.
    """
    return logging.getLogger(name)
