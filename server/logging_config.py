#!/usr/bin/env python3
"""
Centralized logging configuration with structured logging and multiple handlers
"""
import logging
import logging.handlers
import sys
import os
import json
from datetime import datetime, timezone
from typing import Any, Dict


class JSONFormatter(logging.Formatter):
    """Format log records as JSON for better parsing and analysis"""

    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON"""
        log_data: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        # Add extra fields if present
        if hasattr(record, 'extra'):
            log_data.update(record.extra)

        # Add request context if available
        try:
            from flask import has_request_context, request
            if has_request_context():
                log_data["request"] = {
                    "method": request.method,
                    "path": request.path,
                    "remote_addr": request.remote_addr,
                    "user_agent": request.headers.get('User-Agent', 'Unknown')
                }
        except ImportError:
            pass

        return json.dumps(log_data)


class ColoredFormatter(logging.Formatter):
    """Colored console formatter for better readability"""

    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',      # Cyan
        'INFO': '\033[32m',       # Green
        'WARNING': '\033[33m',    # Yellow
        'ERROR': '\033[31m',      # Red
        'CRITICAL': '\033[35m',   # Magenta
        'RESET': '\033[0m'        # Reset
    }

    def format(self, record: logging.LogRecord) -> str:
        """Format log record with colors"""
        # Add color to level name
        levelname = record.levelname
        if levelname in self.COLORS:
            colored_levelname = f"{self.COLORS[levelname]}{levelname}{self.COLORS['RESET']}"
            record.levelname = colored_levelname

        # Format the record
        formatted = super().format(record)

        # Reset level name for next formatting
        record.levelname = levelname

        return formatted


class SecurityFilter(logging.Filter):
    """Filter to prevent logging of sensitive information"""

    SENSITIVE_PATTERNS = [
        'password',
        'token',
        'secret',
        'api_key',
        'apikey',
        'authorization',
        'session',
        'cookie'
    ]

    def filter(self, record: logging.LogRecord) -> bool:
        """Filter out or redact sensitive information"""
        message = record.getMessage().lower()

        # Check if message contains sensitive keywords
        for pattern in self.SENSITIVE_PATTERNS:
            if pattern in message:
                # Redact the sensitive information
                record.msg = record.msg.replace(
                    record.msg,
                    "[REDACTED - Contains sensitive information]"
                )
                break

        return True


def setup_logging(config):
    """
    Setup comprehensive logging configuration

    Args:
        config: AppConfig instance with logging settings
    """
    # Create logs directory if it doesn't exist
    log_dir = "logs"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    # Root logger configuration
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, config.LOG_LEVEL))

    # Remove existing handlers to avoid duplicates
    root_logger.handlers.clear()

    # Console handler with colored output
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, config.LOG_LEVEL))

    if config.FLASK_ENV == "development":
        # Use colored formatter for development
        console_formatter = ColoredFormatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    else:
        # Use JSON formatter for production
        console_formatter = JSONFormatter()

    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)

    # File handler for all logs
    file_handler = logging.handlers.RotatingFileHandler(
        os.path.join(log_dir, 'app.log'),
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=10,
        encoding='utf-8'
    )
    file_handler.setLevel(logging.INFO)
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(file_formatter)
    root_logger.addHandler(file_handler)

    # Error file handler for errors and critical logs
    error_handler = logging.handlers.RotatingFileHandler(
        os.path.join(log_dir, 'error.log'),
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=10,
        encoding='utf-8'
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(file_formatter)
    root_logger.addHandler(error_handler)

    # Security log handler for security-related events
    security_handler = logging.handlers.RotatingFileHandler(
        os.path.join(log_dir, 'security.log'),
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=20,  # Keep more security logs
        encoding='utf-8'
    )
    security_handler.setLevel(logging.INFO)
    security_handler.setFormatter(JSONFormatter())  # Always JSON for security logs

    # Create security logger
    security_logger = logging.getLogger('security')
    security_logger.addHandler(security_handler)
    security_logger.setLevel(logging.INFO)

    # Add security filter to prevent logging sensitive data
    security_filter = SecurityFilter()
    for handler in root_logger.handlers:
        handler.addFilter(security_filter)

    # Configure third-party loggers
    logging.getLogger('werkzeug').setLevel(logging.WARNING)  # Flask dev server
    logging.getLogger('urllib3').setLevel(logging.WARNING)   # HTTP library
    logging.getLogger('pymongo').setLevel(logging.WARNING)   # MongoDB driver

    # Log successful setup
    logger = logging.getLogger(__name__)
    logger.info(f"Logging configured: level={config.LOG_LEVEL}, env={config.FLASK_ENV}")


def get_security_logger():
    """Get the security logger instance"""
    return logging.getLogger('security')


class LogContext:
    """Context manager for adding context to log messages"""

    def __init__(self, logger: logging.Logger, **context):
        self.logger = logger
        self.context = context
        self.old_factory = None

    def __enter__(self):
        self.old_factory = logging.getLogRecordFactory()

        def record_factory(*args, **kwargs):
            record = self.old_factory(*args, **kwargs)
            record.extra = self.context
            return record

        logging.setLogRecordFactory(record_factory)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        logging.setLogRecordFactory(self.old_factory)


def log_security_event(event_type: str, details: Dict[str, Any], severity: str = "INFO"):
    """
    Log a security-related event

    Args:
        event_type: Type of security event (e.g., "authentication_failure", "unauthorized_access")
        details: Dictionary with event details
        severity: Log severity level
    """
    security_logger = get_security_logger()

    log_data = {
        "event_type": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        **details
    }

    message = f"Security Event: {event_type}"

    # Log at appropriate level
    level = getattr(logging, severity.upper(), logging.INFO)
    security_logger.log(level, message, extra=log_data)
