"""
Pytest configuration and fixtures for testing
"""
import pytest
import os
import sys
from datetime import datetime, timezone

# Add server directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'server')))
from config import AppConfig
from database import DatabaseManager


@pytest.fixture(scope='session')
def test_config():
    """Create test configuration"""
    # Set test environment variables
    os.environ['FLASK_ENV'] = 'testing'
    os.environ['FLASK_DEBUG'] = 'false'
    os.environ['SECRET_KEY'] = 'test-secret-key-do-not-use-in-production'
    os.environ['MONGO_URI'] = os.environ.get(
        'TEST_MONGO_URI',
        'mongodb://root:testpassword@localhost:27017/test_insider_threat_db?authSource=admin'
    )
    os.environ['MONGO_DB'] = 'test_insider_threat_db'
    os.environ['RATE_LIMIT_ENABLED'] = 'false'  # Disable for tests

    config = AppConfig.from_env()
    return config


@pytest.fixture(scope='session')
def db_manager(test_config):
    """Create database manager for tests"""
    manager = DatabaseManager(test_config)

    # Try to connect, skip tests if MongoDB not available
    if not manager.connect():
        pytest.skip("MongoDB not available for testing")

    yield manager

    # Cleanup: drop test database
    if manager.db:
        try:
            manager.client.drop_database(test_config.MONGO_DB)
        except Exception:
            pass

    manager.disconnect()


@pytest.fixture
def clean_db(db_manager):
    """Clean database before each test"""
    if db_manager.db:
        # Drop all collections
        for collection_name in db_manager.db.list_collection_names():
            db_manager.db[collection_name].delete_many({})

    yield db_manager.db


@pytest.fixture
def sample_user_data():
    """Sample user data for testing"""
    return {
        'username': 'testuser',
        'password': 'TestPass123!',
        'role': 'user'
    }


@pytest.fixture
def sample_log_data():
    """Sample log data for testing"""
    return {
        'username': 'john.doe',
        'event_type': 'file_access',
        'details': 'Accessed confidential file',
        'severity': 'high',
        'timestamp': datetime.now(timezone.utc)
    }


@pytest.fixture
def sample_device_data():
    """Sample device data for testing"""
    return {
        'name': 'test-workstation-001',
        'ip': '192.168.1.100',
        'os': 'Windows 11',
        'description': 'Test workstation'
    }
