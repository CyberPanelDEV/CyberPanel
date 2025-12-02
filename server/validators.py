#!/usr/bin/env python3
"""
Input validation and sanitization utilities for the Insider Threat API
"""
import re
from typing import Any, Optional, Dict, List
from datetime import datetime
from bson import ObjectId
import ipaddress


class ValidationError(Exception):
    """Custom exception for validation errors"""
    pass


class Validator:
    """Centralized validation logic for API inputs"""

    # Regex patterns
    USERNAME_PATTERN = re.compile(r'^[a-zA-Z0-9_.-]{3,50}$')
    EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    DEVICE_NAME_PATTERN = re.compile(r'^[a-zA-Z0-9_.-]{1,100}$')
    HOSTNAME_PATTERN = re.compile(r'^[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$')

    # Allowed values
    SEVERITY_LEVELS = {'low', 'medium', 'high', 'critical'}
    USER_ROLES = {'user', 'admin', 'analyst', 'auditor'}
    EVENT_TYPES = {'file_access', 'usb_copy', 'application_launch', 'network_access',
                   'authentication_failure', 'privilege_escalation', 'system_event',
                   'user_activity', 'suspicious_file_access', 'network_anomaly'}
    STATUS_VALUES = {'pending', 'acknowledged', 'resolved', 'false_positive'}

    @staticmethod
    def validate_username(username: str) -> str:
        """Validate and sanitize username"""
        if not username or not isinstance(username, str):
            raise ValidationError("Username is required and must be a string")

        username = username.strip()

        if not Validator.USERNAME_PATTERN.match(username):
            raise ValidationError(
                "Username must be 3-50 characters and contain only alphanumeric, underscore, dot, or hyphen"
            )

        return username

    @staticmethod
    def validate_email(email: str) -> str:
        """Validate and sanitize email address"""
        if not email or not isinstance(email, str):
            raise ValidationError("Email is required and must be a string")

        email = email.strip().lower()

        if not Validator.EMAIL_PATTERN.match(email):
            raise ValidationError("Invalid email format")

        if len(email) > 255:
            raise ValidationError("Email address too long")

        return email

    @staticmethod
    def validate_password(password: str, min_length: int = 8) -> str:
        """Validate password strength"""
        if not password or not isinstance(password, str):
            raise ValidationError("Password is required and must be a string")

        if len(password) < min_length:
            raise ValidationError(f"Password must be at least {min_length} characters")

        if len(password) > 128:
            raise ValidationError("Password is too long")

        # Check password complexity
        has_upper = any(c.isupper() for c in password)
        has_lower = any(c.islower() for c in password)
        has_digit = any(c.isdigit() for c in password)
        has_special = any(c in '!@#$%^&*()_+-=[]{}|;:,.<>?' for c in password)

        complexity_score = sum([has_upper, has_lower, has_digit, has_special])

        if complexity_score < 3:
            raise ValidationError(
                "Password must contain at least 3 of: uppercase, lowercase, digits, special characters"
            )

        return password

    @staticmethod
    def validate_role(role: str) -> str:
        """Validate user role"""
        if not role or not isinstance(role, str):
            raise ValidationError("Role is required and must be a string")

        role = role.strip().lower()

        if role not in Validator.USER_ROLES:
            raise ValidationError(f"Invalid role. Must be one of: {', '.join(Validator.USER_ROLES)}")

        return role

    @staticmethod
    def validate_severity(severity: str) -> str:
        """Validate severity level"""
        if not severity or not isinstance(severity, str):
            raise ValidationError("Severity is required and must be a string")

        severity = severity.strip().lower()

        if severity not in Validator.SEVERITY_LEVELS:
            raise ValidationError(
                f"Invalid severity. Must be one of: {', '.join(Validator.SEVERITY_LEVELS)}"
            )

        return severity

    @staticmethod
    def validate_event_type(event_type: str) -> str:
        """Validate event type"""
        if not event_type or not isinstance(event_type, str):
            raise ValidationError("Event type is required and must be a string")

        event_type = event_type.strip().lower()

        if event_type not in Validator.EVENT_TYPES:
            raise ValidationError(
                f"Invalid event type. Must be one of: {', '.join(Validator.EVENT_TYPES)}"
            )

        return event_type

    @staticmethod
    def validate_status(status: str) -> str:
        """Validate status value"""
        if not status or not isinstance(status, str):
            raise ValidationError("Status is required and must be a string")

        status = status.strip().lower()

        if status not in Validator.STATUS_VALUES:
            raise ValidationError(
                f"Invalid status. Must be one of: {', '.join(Validator.STATUS_VALUES)}"
            )

        return status

    @staticmethod
    def validate_device_name(name: str) -> str:
        """Validate device name"""
        if not name or not isinstance(name, str):
            raise ValidationError("Device name is required and must be a string")

        name = name.strip()

        if not Validator.DEVICE_NAME_PATTERN.match(name):
            raise ValidationError(
                "Device name must be 1-100 characters and contain only alphanumeric, underscore, dot, or hyphen"
            )

        return name

    @staticmethod
    def validate_hostname(hostname: str) -> str:
        """Validate hostname"""
        if not hostname or not isinstance(hostname, str):
            raise ValidationError("Hostname is required and must be a string")

        hostname = hostname.strip().lower()

        if not Validator.HOSTNAME_PATTERN.match(hostname):
            raise ValidationError("Invalid hostname format")

        if len(hostname) > 253:
            raise ValidationError("Hostname is too long")

        return hostname

    @staticmethod
    def validate_ip_address(ip: str) -> str:
        """Validate IP address (IPv4 or IPv6)"""
        if not ip or not isinstance(ip, str):
            raise ValidationError("IP address is required and must be a string")

        ip = ip.strip()

        try:
            # This validates both IPv4 and IPv6
            ipaddress.ip_address(ip)
            return ip
        except ValueError:
            raise ValidationError("Invalid IP address format")

    @staticmethod
    def validate_object_id(obj_id: str) -> ObjectId:
        """Validate and convert MongoDB ObjectId"""
        if not obj_id or not isinstance(obj_id, str):
            raise ValidationError("Object ID is required and must be a string")

        try:
            return ObjectId(obj_id)
        except Exception:
            raise ValidationError("Invalid ObjectId format")

    @staticmethod
    def validate_pagination(page: Any, limit: Any) -> tuple[int, int]:
        """Validate pagination parameters"""
        try:
            page = int(page) if page else 1
            limit = int(limit) if limit else 20
        except (ValueError, TypeError):
            raise ValidationError("Page and limit must be integers")

        if page < 1:
            raise ValidationError("Page must be >= 1")

        if limit < 1 or limit > 100:
            raise ValidationError("Limit must be between 1 and 100")

        return page, limit

    @staticmethod
    def validate_string_length(value: str, field_name: str,
                               min_length: int = 0, max_length: int = 1000) -> str:
        """Validate string length"""
        if not isinstance(value, str):
            raise ValidationError(f"{field_name} must be a string")

        value = value.strip()

        if len(value) < min_length:
            raise ValidationError(f"{field_name} must be at least {min_length} characters")

        if len(value) > max_length:
            raise ValidationError(f"{field_name} must not exceed {max_length} characters")

        return value

    @staticmethod
    def sanitize_string(value: str) -> str:
        """Sanitize string input to prevent injection attacks"""
        if not isinstance(value, str):
            return str(value)

        # Remove null bytes
        value = value.replace('\x00', '')

        # Strip leading/trailing whitespace
        value = value.strip()

        return value

    @staticmethod
    def validate_log_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
        """Validate log submission payload"""
        validated = {}

        # Username (optional, default to 'unknown')
        if 'username' in payload:
            validated['username'] = Validator.sanitize_string(str(payload['username']))
            validated['username'] = Validator.validate_string_length(
                validated['username'], 'username', 0, 100
            )
        else:
            validated['username'] = 'unknown'

        # Event type (required)
        if 'event_type' not in payload:
            raise ValidationError("event_type is required")
        validated['event_type'] = Validator.validate_event_type(payload['event_type'])

        # Details (optional)
        if 'details' in payload:
            validated['details'] = Validator.sanitize_string(str(payload['details']))
            validated['details'] = Validator.validate_string_length(
                validated['details'], 'details', 0, 5000
            )
        else:
            validated['details'] = ''

        # Severity (optional, with default)
        if 'severity' in payload:
            validated['severity'] = Validator.validate_severity(payload['severity'])

        # Agent (optional)
        if 'agent' in payload:
            validated['agent'] = Validator.sanitize_string(str(payload['agent']))
            validated['agent'] = Validator.validate_string_length(
                validated['agent'], 'agent', 0, 200
            )

        return validated

    @staticmethod
    def validate_device_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
        """Validate device registration payload"""
        validated = {}

        # Name (required)
        if 'name' not in payload:
            raise ValidationError("name is required")
        validated['name'] = Validator.validate_device_name(payload['name'])

        # IP (required)
        if 'ip' not in payload:
            raise ValidationError("ip is required")
        validated['ip'] = Validator.validate_ip_address(payload['ip'])

        # OS (optional)
        if 'os' in payload:
            validated['os'] = Validator.sanitize_string(str(payload['os']))
            validated['os'] = Validator.validate_string_length(
                validated['os'], 'os', 0, 100
            )

        # Description (optional)
        if 'description' in payload:
            validated['description'] = Validator.sanitize_string(str(payload['description']))
            validated['description'] = Validator.validate_string_length(
                validated['description'], 'description', 0, 500
            )

        return validated


class RateLimiter:
    """Simple in-memory rate limiter"""

    def __init__(self):
        self.requests: Dict[str, List[float]] = {}

    def is_rate_limited(self, identifier: str, max_requests: int = 100,
                       window_seconds: int = 60) -> bool:
        """
        Check if an identifier has exceeded rate limit

        Args:
            identifier: Unique identifier (IP, user ID, etc.)
            max_requests: Maximum number of requests allowed
            window_seconds: Time window in seconds

        Returns:
            True if rate limited, False otherwise
        """
        current_time = datetime.now().timestamp()
        window_start = current_time - window_seconds

        # Clean old requests
        if identifier in self.requests:
            self.requests[identifier] = [
                req_time for req_time in self.requests[identifier]
                if req_time > window_start
            ]
        else:
            self.requests[identifier] = []

        # Check if rate limited
        if len(self.requests[identifier]) >= max_requests:
            return True

        # Add current request
        self.requests[identifier].append(current_time)
        return False

    def cleanup_old_entries(self, max_age_seconds: int = 3600):
        """Remove old entries to prevent memory bloat"""
        current_time = datetime.now().timestamp()
        cutoff_time = current_time - max_age_seconds

        # Remove identifiers with no recent requests
        to_remove = []
        for identifier, timestamps in self.requests.items():
            if not timestamps or max(timestamps) < cutoff_time:
                to_remove.append(identifier)

        for identifier in to_remove:
            del self.requests[identifier]
