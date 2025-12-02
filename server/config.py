#!/usr/bin/env python3
"""
Configuration management with validation and type checking
"""
import os
import secrets
from typing import Optional
from dataclasses import dataclass


class ConfigError(Exception):
    """Exception raised for configuration errors"""
    pass


@dataclass
class AppConfig:
    """Application configuration with validation"""

    # Flask settings
    SECRET_KEY: str
    FLASK_ENV: str
    FLASK_DEBUG: bool
    PORT: int
    HOST: str

    # MongoDB settings
    MONGO_URI: str
    MONGO_DB: str
    MONGO_CONNECT_RETRIES: int
    MONGO_RETRY_DELAY: float
    MONGO_SERVER_SELECTION_TIMEOUT: int

    # Security settings
    NGINX_CLIENT_VERIFY: bool
    PASSWORD_MIN_LENGTH: int
    SESSION_COOKIE_SECURE: bool
    SESSION_COOKIE_HTTPONLY: bool
    SESSION_COOKIE_SAMESITE: str

    # Rate limiting
    RATE_LIMIT_ENABLED: bool
    RATE_LIMIT_MAX_REQUESTS: int
    RATE_LIMIT_WINDOW_SECONDS: int

    # Logging
    LOG_LEVEL: str
    LOG_FORMAT: str

    # CORS
    CORS_ORIGINS: list[str]

    @classmethod
    def from_env(cls) -> 'AppConfig':
        """Load configuration from environment variables with validation"""

        # Flask settings
        secret_key = os.environ.get("SECRET_KEY")
        if not secret_key or secret_key == "your-secret-key-here":
            if cls._get_bool("FLASK_DEBUG", False):
                # Generate a random secret key for development
                secret_key = secrets.token_hex(32)
                print(f"WARNING: Using generated SECRET_KEY for development: {secret_key}")
            else:
                raise ConfigError(
                    "SECRET_KEY must be set in production. Generate one with: python -c 'import secrets; print(secrets.token_hex(32))'"
                )

        flask_env = os.environ.get("FLASK_ENV", "production")
        if flask_env not in ("development", "production", "testing"):
            raise ConfigError(f"Invalid FLASK_ENV: {flask_env}")

        flask_debug = cls._get_bool("FLASK_DEBUG", flask_env == "development")

        try:
            port = int(os.environ.get("PORT", "5000"))
            if not 1 <= port <= 65535:
                raise ValueError("Port out of range")
        except ValueError as e:
            raise ConfigError(f"Invalid PORT: {e}")

        host = os.environ.get("HOST", "0.0.0.0")

        # MongoDB settings
        mongo_uri = os.environ.get("MONGO_URI")
        if not mongo_uri:
            raise ConfigError("MONGO_URI must be set")

        # Validate MongoDB URI format
        if not (mongo_uri.startswith("mongodb://") or mongo_uri.startswith("mongodb+srv://")):
            raise ConfigError("MONGO_URI must start with mongodb:// or mongodb+srv://")

        mongo_db = os.environ.get("MONGO_DB", "insider_threat_db")

        try:
            mongo_connect_retries = int(os.environ.get("MONGO_CONNECT_RETRIES", "5"))
            if mongo_connect_retries < 1:
                raise ValueError("Must be >= 1")
        except ValueError as e:
            raise ConfigError(f"Invalid MONGO_CONNECT_RETRIES: {e}")

        try:
            mongo_retry_delay = float(os.environ.get("MONGO_RETRY_DELAY", "2.0"))
            if mongo_retry_delay < 0:
                raise ValueError("Must be >= 0")
        except ValueError as e:
            raise ConfigError(f"Invalid MONGO_RETRY_DELAY: {e}")

        try:
            mongo_timeout = int(os.environ.get("MONGO_SERVER_SELECTION_TIMEOUT", "5000"))
            if mongo_timeout < 1000:
                raise ValueError("Must be >= 1000ms")
        except ValueError as e:
            raise ConfigError(f"Invalid MONGO_SERVER_SELECTION_TIMEOUT: {e}")

        # Security settings
        nginx_client_verify = cls._get_bool("NGINX_CLIENT_VERIFY", True)

        try:
            password_min_length = int(os.environ.get("PASSWORD_MIN_LENGTH", "8"))
            if password_min_length < 6:
                raise ValueError("Must be >= 6")
        except ValueError as e:
            raise ConfigError(f"Invalid PASSWORD_MIN_LENGTH: {e}")

        session_cookie_secure = cls._get_bool("SESSION_COOKIE_SECURE", not flask_debug)
        session_cookie_httponly = cls._get_bool("SESSION_COOKIE_HTTPONLY", True)
        session_cookie_samesite = os.environ.get("SESSION_COOKIE_SAMESITE", "Lax")

        if session_cookie_samesite not in ("Strict", "Lax", "None"):
            raise ConfigError(f"Invalid SESSION_COOKIE_SAMESITE: {session_cookie_samesite}")

        # Rate limiting
        rate_limit_enabled = cls._get_bool("RATE_LIMIT_ENABLED", True)

        try:
            rate_limit_max = int(os.environ.get("RATE_LIMIT_MAX_REQUESTS", "100"))
            if rate_limit_max < 1:
                raise ValueError("Must be >= 1")
        except ValueError as e:
            raise ConfigError(f"Invalid RATE_LIMIT_MAX_REQUESTS: {e}")

        try:
            rate_limit_window = int(os.environ.get("RATE_LIMIT_WINDOW_SECONDS", "60"))
            if rate_limit_window < 1:
                raise ValueError("Must be >= 1")
        except ValueError as e:
            raise ConfigError(f"Invalid RATE_LIMIT_WINDOW_SECONDS: {e}")

        # Logging
        log_level = os.environ.get("LOG_LEVEL", "INFO").upper()
        if log_level not in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
            raise ConfigError(f"Invalid LOG_LEVEL: {log_level}")

        log_format = os.environ.get(
            "LOG_FORMAT",
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )

        # CORS
        cors_origins_str = os.environ.get("CORS_ORIGINS", "*")
        if cors_origins_str == "*":
            cors_origins = ["*"]
        else:
            cors_origins = [origin.strip() for origin in cors_origins_str.split(",")]

        return cls(
            SECRET_KEY=secret_key,
            FLASK_ENV=flask_env,
            FLASK_DEBUG=flask_debug,
            PORT=port,
            HOST=host,
            MONGO_URI=mongo_uri,
            MONGO_DB=mongo_db,
            MONGO_CONNECT_RETRIES=mongo_connect_retries,
            MONGO_RETRY_DELAY=mongo_retry_delay,
            MONGO_SERVER_SELECTION_TIMEOUT=mongo_timeout,
            NGINX_CLIENT_VERIFY=nginx_client_verify,
            PASSWORD_MIN_LENGTH=password_min_length,
            SESSION_COOKIE_SECURE=session_cookie_secure,
            SESSION_COOKIE_HTTPONLY=session_cookie_httponly,
            SESSION_COOKIE_SAMESITE=session_cookie_samesite,
            RATE_LIMIT_ENABLED=rate_limit_enabled,
            RATE_LIMIT_MAX_REQUESTS=rate_limit_max,
            RATE_LIMIT_WINDOW_SECONDS=rate_limit_window,
            LOG_LEVEL=log_level,
            LOG_FORMAT=log_format,
            CORS_ORIGINS=cors_origins
        )

    @staticmethod
    def _get_bool(key: str, default: bool = False) -> bool:
        """Parse boolean environment variable"""
        value = os.environ.get(key)
        if value is None:
            return default
        return value.lower() in ("1", "true", "yes", "on")

    def is_production(self) -> bool:
        """Check if running in production mode"""
        return self.FLASK_ENV == "production"

    def is_development(self) -> bool:
        """Check if running in development mode"""
        return self.FLASK_ENV == "development"

    def validate(self) -> None:
        """Validate configuration for production deployment"""
        issues = []

        if self.is_production():
            if self.FLASK_DEBUG:
                issues.append("FLASK_DEBUG should be False in production")

            if not self.SESSION_COOKIE_SECURE:
                issues.append("SESSION_COOKIE_SECURE should be True in production")

            if "*" in self.CORS_ORIGINS:
                issues.append("CORS_ORIGINS should not be '*' in production")

            if "rootpassword" in self.MONGO_URI or "your-secret" in self.MONGO_URI:
                issues.append("MONGO_URI contains default/weak credentials")

            if len(self.SECRET_KEY) < 32:
                issues.append("SECRET_KEY should be at least 32 characters")

        if issues:
            raise ConfigError(f"Configuration validation failed:\n" + "\n".join(f"  - {issue}" for issue in issues))

    def __repr__(self) -> str:
        """Safe representation that doesn't leak secrets"""
        return (
            f"AppConfig("
            f"FLASK_ENV={self.FLASK_ENV}, "
            f"FLASK_DEBUG={self.FLASK_DEBUG}, "
            f"PORT={self.PORT}, "
            f"MONGO_DB={self.MONGO_DB}, "
            f"RATE_LIMIT_ENABLED={self.RATE_LIMIT_ENABLED})"
        )


# Global config instance
config: Optional[AppConfig] = None


def get_config() -> AppConfig:
    """Get or create global config instance"""
    global config
    if config is None:
        config = AppConfig.from_env()
    return config


def reload_config() -> AppConfig:
    """Force reload configuration from environment"""
    global config
    config = AppConfig.from_env()
    return config
