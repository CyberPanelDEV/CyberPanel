"""
Unit tests for config module
"""
import pytest
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'server'))
from config import AppConfig, ConfigError


class TestAppConfig:
    """Test cases for AppConfig class"""

    def test_config_from_env_development(self):
        """Test configuration loading in development mode"""
        os.environ['FLASK_ENV'] = 'development'
        os.environ['SECRET_KEY'] = 'test-secret-key'
        os.environ['MONGO_URI'] = 'mongodb://localhost:27017/test_db'

        config = AppConfig.from_env()

        assert config.FLASK_ENV == 'development'
        assert config.is_development()
        assert not config.is_production()
        assert config.FLASK_DEBUG == True  # Default for development

    def test_config_from_env_production(self):
        """Test configuration loading in production mode"""
        os.environ['FLASK_ENV'] = 'production'
        os.environ['SECRET_KEY'] = 'production-secret-key-very-long-and-secure'
        os.environ['MONGO_URI'] = 'mongodb://localhost:27017/prod_db'
        os.environ['FLASK_DEBUG'] = 'false'

        config = AppConfig.from_env()

        assert config.FLASK_ENV == 'production'
        assert config.is_production()
        assert not config.is_development()
        assert config.FLASK_DEBUG == False

    def test_config_missing_secret_key_production(self):
        """Test that production requires SECRET_KEY"""
        os.environ['FLASK_ENV'] = 'production'
        os.environ['FLASK_DEBUG'] = 'false'
        os.environ['MONGO_URI'] = 'mongodb://localhost:27017/test_db'

        # Remove SECRET_KEY
        if 'SECRET_KEY' in os.environ:
            del os.environ['SECRET_KEY']

        with pytest.raises(ConfigError, match="SECRET_KEY must be set"):
            AppConfig.from_env()

    def test_config_missing_mongo_uri(self):
        """Test that MONGO_URI is required"""
        os.environ['SECRET_KEY'] = 'test-secret-key'

        # Remove MONGO_URI
        if 'MONGO_URI' in os.environ:
            del os.environ['MONGO_URI']

        with pytest.raises(ConfigError, match="MONGO_URI must be set"):
            AppConfig.from_env()

    def test_config_invalid_mongo_uri(self):
        """Test validation of MONGO_URI format"""
        os.environ['SECRET_KEY'] = 'test-secret-key'
        os.environ['MONGO_URI'] = 'invalid-uri-format'

        with pytest.raises(ConfigError, match="must start with mongodb://"):
            AppConfig.from_env()

    def test_config_bool_parsing(self):
        """Test boolean environment variable parsing"""
        os.environ['FLASK_ENV'] = 'testing'
        os.environ['SECRET_KEY'] = 'test-secret'
        os.environ['MONGO_URI'] = 'mongodb://localhost:27017/test'

        # Test various boolean values
        os.environ['FLASK_DEBUG'] = '1'
        config = AppConfig.from_env()
        assert config.FLASK_DEBUG == True

        os.environ['FLASK_DEBUG'] = 'true'
        config = AppConfig.from_env()
        assert config.FLASK_DEBUG == True

        os.environ['FLASK_DEBUG'] = 'false'
        config = AppConfig.from_env()
        assert config.FLASK_DEBUG == False

        os.environ['FLASK_DEBUG'] = '0'
        config = AppConfig.from_env()
        assert config.FLASK_DEBUG == False

    def test_config_defaults(self):
        """Test default configuration values"""
        os.environ['FLASK_ENV'] = 'testing'
        os.environ['SECRET_KEY'] = 'test-secret'
        os.environ['MONGO_URI'] = 'mongodb://localhost:27017/test'

        # Remove optional settings
        for key in ['PORT', 'LOG_LEVEL', 'RATE_LIMIT_ENABLED']:
            if key in os.environ:
                del os.environ[key]

        config = AppConfig.from_env()

        assert config.PORT == 5000  # Default port
        assert config.LOG_LEVEL == 'INFO'  # Default log level
        assert config.RATE_LIMIT_ENABLED == True  # Default enabled

    def test_config_repr_no_secrets(self):
        """Test that __repr__ doesn't leak secrets"""
        os.environ['SECRET_KEY'] = 'super-secret-key'
        os.environ['MONGO_URI'] = 'mongodb://user:password@localhost:27017/db'

        config = AppConfig.from_env()
        repr_str = repr(config)

        # Ensure secrets are not in repr
        assert 'super-secret-key' not in repr_str
        assert 'password' not in repr_str
