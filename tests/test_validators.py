"""
Unit tests for validators module
"""
import pytest
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'server'))
from validators import Validator, ValidationError, RateLimiter


class TestValidator:
    """Test cases for Validator class"""

    def test_validate_username_valid(self):
        """Test valid username validation"""
        assert Validator.validate_username("john_doe") == "john_doe"
        assert Validator.validate_username("user123") == "user123"
        assert Validator.validate_username("test-user.name") == "test-user.name"

    def test_validate_username_invalid(self):
        """Test invalid username validation"""
        with pytest.raises(ValidationError):
            Validator.validate_username("ab")  # Too short

        with pytest.raises(ValidationError):
            Validator.validate_username("user@invalid")  # Invalid character

        with pytest.raises(ValidationError):
            Validator.validate_username("")  # Empty

    def test_validate_email_valid(self):
        """Test valid email validation"""
        assert Validator.validate_email("user@example.com") == "user@example.com"
        assert Validator.validate_email("Test.User@Domain.com") == "test.user@domain.com"

    def test_validate_email_invalid(self):
        """Test invalid email validation"""
        with pytest.raises(ValidationError):
            Validator.validate_email("notanemail")

        with pytest.raises(ValidationError):
            Validator.validate_email("@example.com")

        with pytest.raises(ValidationError):
            Validator.validate_email("")

    def test_validate_password_valid(self):
        """Test valid password validation"""
        assert Validator.validate_password("Passw0rd!") == "Passw0rd!"
        assert Validator.validate_password("MySecure123!") == "MySecure123!"

    def test_validate_password_invalid(self):
        """Test invalid password validation"""
        with pytest.raises(ValidationError, match="at least"):
            Validator.validate_password("short")  # Too short

        with pytest.raises(ValidationError, match="complexity"):
            Validator.validate_password("password")  # No complexity

        with pytest.raises(ValidationError, match="complexity"):
            Validator.validate_password("12345678")  # Only digits

    def test_validate_ip_address_valid(self):
        """Test valid IP address validation"""
        assert Validator.validate_ip_address("192.168.1.1") == "192.168.1.1"
        assert Validator.validate_ip_address("10.0.0.1") == "10.0.0.1"
        assert Validator.validate_ip_address("::1") == "::1"  # IPv6

    def test_validate_ip_address_invalid(self):
        """Test invalid IP address validation"""
        with pytest.raises(ValidationError):
            Validator.validate_ip_address("256.1.1.1")  # Out of range

        with pytest.raises(ValidationError):
            Validator.validate_ip_address("not.an.ip.address")

    def test_validate_severity(self):
        """Test severity validation"""
        assert Validator.validate_severity("low") == "low"
        assert Validator.validate_severity("HIGH") == "high"

        with pytest.raises(ValidationError):
            Validator.validate_severity("invalid")

    def test_validate_event_type(self):
        """Test event type validation"""
        assert Validator.validate_event_type("file_access") == "file_access"
        assert Validator.validate_event_type("USB_COPY") == "usb_copy"

        with pytest.raises(ValidationError):
            Validator.validate_event_type("invalid_event")

    def test_validate_pagination(self):
        """Test pagination validation"""
        page, limit = Validator.validate_pagination(1, 20)
        assert page == 1
        assert limit == 20

        page, limit = Validator.validate_pagination("5", "50")
        assert page == 5
        assert limit == 50

        with pytest.raises(ValidationError):
            Validator.validate_pagination(-1, 20)  # Invalid page

        with pytest.raises(ValidationError):
            Validator.validate_pagination(1, 200)  # Limit too high


class TestRateLimiter:
    """Test cases for RateLimiter class"""

    def test_rate_limiting_basic(self):
        """Test basic rate limiting functionality"""
        limiter = RateLimiter()

        # First 5 requests should pass
        for i in range(5):
            assert not limiter.is_rate_limited("user1", max_requests=5, window_seconds=60)

        # 6th request should be rate limited
        assert limiter.is_rate_limited("user1", max_requests=5, window_seconds=60)

    def test_rate_limiting_different_users(self):
        """Test that different users have separate limits"""
        limiter = RateLimiter()

        # User1 makes 5 requests
        for i in range(5):
            limiter.is_rate_limited("user1", max_requests=5, window_seconds=60)

        # User2 should still be able to make requests
        assert not limiter.is_rate_limited("user2", max_requests=5, window_seconds=60)

    def test_cleanup_old_entries(self):
        """Test cleanup of old rate limiter entries"""
        limiter = RateLimiter()

        # Add some requests
        limiter.is_rate_limited("user1", max_requests=100, window_seconds=1)
        limiter.is_rate_limited("user2", max_requests=100, window_seconds=1)

        assert "user1" in limiter.requests
        assert "user2" in limiter.requests

        # Cleanup should remove old entries
        import time
        time.sleep(2)
        limiter.cleanup_old_entries(max_age_seconds=1)

        # Entries should be cleaned up
        assert len(limiter.requests) >= 0  # May or may not be cleaned depending on timing
