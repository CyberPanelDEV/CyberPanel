#!/usr/bin/env python3
"""
Middleware for Flask application including rate limiting, security headers, and request logging
"""
import logging
import time
from functools import wraps
from flask import request, jsonify, g
from typing import Callable
from .validators import RateLimiter

log = logging.getLogger("insider-api.middleware")

# Global rate limiter instance
rate_limiter = RateLimiter()


def get_client_identifier() -> str:
    """
    Get unique identifier for the client (for rate limiting)
    Priority: mTLS certificate CN > IP address
    """
    # Check for mTLS client CN from Nginx headers
    client_cn = request.headers.get('X-SSL-Client-S-DN', '').split('CN=')
    if len(client_cn) > 1:
        cn = client_cn[1].split(',')[0].strip()
        if cn:
            return f"cert:{cn}"

    # Fallback to IP address
    # Check for proxy headers first
    forwarded_for = request.headers.get('X-Forwarded-For')
    if forwarded_for:
        # Take the first IP in the chain
        return f"ip:{forwarded_for.split(',')[0].strip()}"

    return f"ip:{request.remote_addr}"


def rate_limit(max_requests: int = 100, window_seconds: int = 60):
    """
    Decorator to apply rate limiting to routes

    Args:
        max_requests: Maximum number of requests allowed
        window_seconds: Time window in seconds

    Example:
        @app.route("/api/sensitive")
        @rate_limit(max_requests=10, window_seconds=60)
        def sensitive_endpoint():
            return "OK"
    """
    def decorator(f: Callable):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            identifier = get_client_identifier()

            if rate_limiter.is_rate_limited(identifier, max_requests, window_seconds):
                log.warning(f"Rate limit exceeded for {identifier}")
                return jsonify({
                    "error": "rate_limit_exceeded",
                    "message": f"Too many requests. Maximum {max_requests} requests per {window_seconds} seconds."
                }), 429

            return f(*args, **kwargs)
        return decorated_function
    return decorator


def add_security_headers(response):
    """
    Add security headers to all responses

    Headers added:
    - X-Content-Type-Options: nosniff
    - X-Frame-Options: DENY
    - X-XSS-Protection: 1; mode=block
    - Strict-Transport-Security (HSTS)
    - Content-Security-Policy
    """
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'

    # HSTS - enforce HTTPS (only in production with HTTPS)
    if request.is_secure:
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'

    # Content Security Policy
    csp_directives = [
        "default-src 'self'",
        "script-src 'self' 'unsafe-inline' 'unsafe-eval'",  # Adjust for your needs
        "style-src 'self' 'unsafe-inline'",
        "img-src 'self' data: https:",
        "font-src 'self' data:",
        "connect-src 'self'",
        "frame-ancestors 'none'",
        "base-uri 'self'",
        "form-action 'self'"
    ]
    response.headers['Content-Security-Policy'] = '; '.join(csp_directives)

    # Remove server header for security
    response.headers.pop('Server', None)

    return response


def log_request():
    """
    Log all incoming requests with timing information
    Should be called before request
    """
    g.start_time = time.time()

    # Log request details
    client_id = get_client_identifier()
    log.info(f"Request: {request.method} {request.path} from {client_id}")

    # Log mTLS information if available
    client_verify = request.headers.get('X-SSL-Client-Verify', 'NONE')
    if client_verify != 'NONE':
        client_dn = request.headers.get('X-SSL-Client-S-DN', 'Unknown')
        log.debug(f"mTLS: Verify={client_verify}, DN={client_dn}")


def log_response(response):
    """
    Log response with timing information
    Should be called after request
    """
    # Calculate request duration
    duration_ms = 0
    if hasattr(g, 'start_time'):
        duration_ms = (time.time() - g.start_time) * 1000

    client_id = get_client_identifier()
    log.info(
        f"Response: {request.method} {request.path} "
        f"status={response.status_code} "
        f"client={client_id} "
        f"duration={duration_ms:.2f}ms"
    )

    return response


def sanitize_request_data():
    """
    Sanitize request data to prevent common attacks
    Should be called before request
    """
    # Check for suspicious patterns in query parameters
    for key, value in request.args.items():
        if isinstance(value, str):
            # Check for SQL injection patterns
            suspicious_patterns = [
                "' or '1'='1",
                "; drop table",
                "-- ",
                "/*",
                "xp_",
                "union select"
            ]
            value_lower = value.lower()
            for pattern in suspicious_patterns:
                if pattern in value_lower:
                    log.warning(f"Suspicious pattern detected in query param '{key}': {value}")
                    # You could choose to block the request here
                    # For now, just log it

    # Check content-length to prevent payload bombs
    content_length = request.content_length
    if content_length and content_length > 10 * 1024 * 1024:  # 10MB limit
        log.warning(f"Large payload detected: {content_length} bytes")
        return jsonify({
            "error": "payload_too_large",
            "message": "Request payload exceeds maximum size of 10MB"
        }), 413


def validate_content_type():
    """
    Validate Content-Type header for POST/PUT/PATCH requests
    Should be called before request
    """
    if request.method in ['POST', 'PUT', 'PATCH']:
        # Skip if no body
        if request.content_length == 0:
            return

        content_type = request.content_type

        # For JSON APIs, enforce application/json
        if request.path.startswith('/api/'):
            if not content_type or 'application/json' not in content_type:
                return jsonify({
                    "error": "invalid_content_type",
                    "message": "Content-Type must be application/json"
                }), 415


class SecurityMiddleware:
    """Middleware class to encapsulate all security-related middleware"""

    def __init__(self, app, config):
        self.app = app
        self.config = config
        self._register_middleware()

    def _register_middleware(self):
        """Register all middleware with the Flask app"""

        # Before request handlers
        @self.app.before_request
        def before_request_handler():
            # Log request
            log_request()

            # Sanitize request data
            sanitize_result = sanitize_request_data()
            if sanitize_result:
                return sanitize_result

            # Validate content type
            content_type_result = validate_content_type()
            if content_type_result:
                return content_type_result

        # After request handlers
        @self.app.after_request
        def after_request_handler(response):
            # Add security headers
            response = add_security_headers(response)

            # Log response
            response = log_response(response)

            return response

        # Cleanup old rate limiter entries periodically
        @self.app.before_request
        def cleanup_rate_limiter():
            # Only cleanup occasionally to avoid overhead
            if time.time() % 100 < 1:  # Roughly every 100 seconds
                rate_limiter.cleanup_old_entries()


def require_api_key(f: Callable):
    """
    Decorator to require API key authentication for routes
    API key should be passed in X-API-Key header

    Example:
        @app.route("/api/admin/stats")
        @require_api_key
        def admin_stats():
            return "stats"
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        api_key = request.headers.get('X-API-Key')

        if not api_key:
            log.warning(f"Missing API key for {request.path}")
            return jsonify({
                "error": "missing_api_key",
                "message": "X-API-Key header is required"
            }), 401

        # TODO: Validate API key against database
        # For now, this is a placeholder
        # In production, check against stored API keys

        return f(*args, **kwargs)
    return decorated_function


def cors_preflight_response():
    """
    Generate response for CORS preflight requests (OPTIONS)

    Returns:
        Tuple of (response_body, status_code, headers)
    """
    return '', 204, {
        'Access-Control-Allow-Origin': request.headers.get('Origin', '*'),
        'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE, OPTIONS',
        'Access-Control-Allow-Headers': 'Content-Type, Authorization, X-API-Key',
        'Access-Control-Max-Age': '3600'
    }
