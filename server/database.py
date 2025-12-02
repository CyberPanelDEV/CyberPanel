#!/usr/bin/env python3
"""
Database connection and management with improved error handling and connection pooling
"""
import logging
import time
from typing import Optional
from pymongo import MongoClient, ASCENDING, DESCENDING, IndexModel
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError, OperationFailure
from .config import AppConfig

log = logging.getLogger("insider-api.database")


class DatabaseManager:
    """Manages MongoDB connection with retry logic and index management"""

    def __init__(self, config: AppConfig):
        self.config = config
        self.client: Optional[MongoClient] = None
        self.db = None
        self._connected = False

    def connect(self) -> bool:
        """
        Connect to MongoDB with retry logic

        Returns:
            True if connected successfully, False otherwise
        """
        attempt = 0
        last_exc = None

        while attempt < self.config.MONGO_CONNECT_RETRIES:
            try:
                log.info(f"Attempting to connect to MongoDB (attempt {attempt + 1}/{self.config.MONGO_CONNECT_RETRIES})")

                self.client = MongoClient(
                    self.config.MONGO_URI,
                    serverSelectionTimeoutMS=self.config.MONGO_SERVER_SELECTION_TIMEOUT,
                    connectTimeoutMS=5000,
                    socketTimeoutMS=5000,
                    maxPoolSize=50,
                    minPoolSize=10,
                    maxIdleTimeMS=45000,
                    retryWrites=True,
                    retryReads=True
                )

                # Validate connection with ping
                self.client.admin.command("ping")

                # Get database
                self.db = self.client.get_database(self.config.MONGO_DB)

                self._connected = True
                log.info(f"Successfully connected to MongoDB database: {self.config.MONGO_DB}")

                # Setup indexes
                self._setup_indexes()

                return True

            except (ConnectionFailure, ServerSelectionTimeoutError) as e:
                log.warning(f"MongoDB connection attempt {attempt + 1} failed: {e}")
                last_exc = e
                attempt += 1

                if attempt < self.config.MONGO_CONNECT_RETRIES:
                    log.info(f"Retrying in {self.config.MONGO_RETRY_DELAY} seconds...")
                    time.sleep(self.config.MONGO_RETRY_DELAY)

            except OperationFailure as e:
                log.error(f"MongoDB authentication failed: {e}")
                last_exc = e
                break

            except Exception as e:
                log.error(f"Unexpected error connecting to MongoDB: {e}")
                last_exc = e
                break

        # All retries failed
        if last_exc:
            log.error(f"Failed to connect to MongoDB after {self.config.MONGO_CONNECT_RETRIES} attempts: {last_exc}")

        self._connected = False
        return False

    def _setup_indexes(self):
        """Create database indexes for performance optimization"""
        if not self.db:
            log.warning("Cannot setup indexes: database not connected")
            return

        try:
            # Logs collection indexes
            logs_indexes = [
                IndexModel([("timestamp", DESCENDING)], name="timestamp_desc"),
                IndexModel([("event_type", ASCENDING)], name="event_type_asc"),
                IndexModel([("username", ASCENDING)], name="username_asc"),
                IndexModel([("severity", ASCENDING)], name="severity_asc"),
                IndexModel([("mtls_client_cn", ASCENDING)], name="mtls_client_cn_asc"),
                IndexModel([
                    ("username", "text"),
                    ("event_type", "text"),
                    ("details", "text")
                ], name="text_search"),
            ]
            self.db.logs.create_indexes(logs_indexes)
            log.info("Created indexes for 'logs' collection")

            # Users collection indexes
            users_indexes = [
                IndexModel([("username", ASCENDING)], unique=True, name="username_unique"),
                IndexModel([("session_token", ASCENDING)], sparse=True, name="session_token_asc"),
                IndexModel([("last_login", DESCENDING)], name="last_login_desc"),
            ]
            self.db.users.create_indexes(users_indexes)
            log.info("Created indexes for 'users' collection")

            # Devices collection indexes
            devices_indexes = [
                IndexModel([("name", ASCENDING)], unique=True, name="name_unique"),
                IndexModel([("ip", ASCENDING)], name="ip_asc"),
                IndexModel([("last_seen", DESCENDING)], name="last_seen_desc"),
                IndexModel([("status", ASCENDING)], name="status_asc"),
            ]
            self.db.devices.create_indexes(devices_indexes)
            log.info("Created indexes for 'devices' collection")

            # Events collection indexes
            events_indexes = [
                IndexModel([("device_id", ASCENDING)], name="device_id_asc"),
                IndexModel([("timestamp", DESCENDING)], name="timestamp_desc"),
                IndexModel([("severity", ASCENDING)], name="severity_asc"),
                IndexModel([("status", ASCENDING)], name="status_asc"),
                IndexModel([("type", ASCENDING)], name="type_asc"),
            ]
            self.db.events.create_indexes(events_indexes)
            log.info("Created indexes for 'events' collection")

            # Compliance collection indexes
            compliance_indexes = [
                IndexModel([("timestamp", DESCENDING)], name="timestamp_desc"),
                IndexModel([("hostname", ASCENDING)], name="hostname_asc"),
                IndexModel([("mtls_client_cn", ASCENDING)], name="mtls_client_cn_asc"),
            ]
            self.db.compliance.create_indexes(compliance_indexes)
            log.info("Created indexes for 'compliance' collection")

            # Scans collection indexes
            scans_indexes = [
                IndexModel([("start_time", DESCENDING)], name="start_time_desc"),
                IndexModel([("security_score", DESCENDING)], name="security_score_desc"),
            ]
            self.db.scans.create_indexes(scans_indexes)
            log.info("Created indexes for 'scans' collection")

        except Exception as e:
            log.error(f"Error creating indexes: {e}")
            # Don't fail startup if index creation fails
            pass

    def disconnect(self):
        """Close MongoDB connection"""
        if self.client:
            try:
                self.client.close()
                log.info("Disconnected from MongoDB")
            except Exception as e:
                log.error(f"Error disconnecting from MongoDB: {e}")
            finally:
                self.client = None
                self.db = None
                self._connected = False

    def is_connected(self) -> bool:
        """Check if database is connected"""
        if not self._connected or not self.client:
            return False

        try:
            # Ping database to verify connection
            self.client.admin.command("ping", maxTimeMS=1000)
            return True
        except Exception:
            self._connected = False
            return False

    def health_check(self) -> dict:
        """
        Perform comprehensive health check

        Returns:
            Dictionary with health status information
        """
        if not self.client:
            return {
                "status": "disconnected",
                "connected": False,
                "error": "Client not initialized"
            }

        try:
            # Ping server
            start_time = time.time()
            self.client.admin.command("ping")
            ping_time = (time.time() - start_time) * 1000  # ms

            # Get server info
            server_info = self.client.server_info()

            # Get database stats
            db_stats = self.db.command("dbStats") if self.db else {}

            return {
                "status": "connected",
                "connected": True,
                "ping_ms": round(ping_time, 2),
                "mongodb_version": server_info.get("version", "unknown"),
                "database": self.config.MONGO_DB,
                "collections": db_stats.get("collections", 0),
                "data_size_mb": round(db_stats.get("dataSize", 0) / (1024 * 1024), 2),
                "storage_size_mb": round(db_stats.get("storageSize", 0) / (1024 * 1024), 2)
            }

        except ConnectionFailure:
            return {
                "status": "connection_failed",
                "connected": False,
                "error": "Cannot connect to MongoDB"
            }
        except ServerSelectionTimeoutError:
            return {
                "status": "timeout",
                "connected": False,
                "error": "Server selection timeout"
            }
        except Exception as e:
            return {
                "status": "error",
                "connected": False,
                "error": str(e)
            }

    def get_collection_stats(self) -> dict:
        """Get statistics for all collections"""
        if not self.db or not self.is_connected():
            return {}

        stats = {}
        try:
            collection_names = ['logs', 'users', 'devices', 'events', 'compliance', 'scans']
            for col_name in collection_names:
                try:
                    col_stats = self.db.command("collStats", col_name)
                    stats[col_name] = {
                        "count": col_stats.get("count", 0),
                        "size_mb": round(col_stats.get("size", 0) / (1024 * 1024), 2),
                        "avg_obj_size": col_stats.get("avgObjSize", 0)
                    }
                except Exception:
                    # Collection might not exist yet
                    stats[col_name] = {"count": 0, "size_mb": 0, "avg_obj_size": 0}

        except Exception as e:
            log.error(f"Error getting collection stats: {e}")

        return stats

    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.disconnect()


# Global database manager instance
db_manager: Optional[DatabaseManager] = None


def get_db_manager() -> Optional[DatabaseManager]:
    """Get global database manager instance"""
    return db_manager


def init_db_manager(config: AppConfig) -> DatabaseManager:
    """Initialize global database manager"""
    global db_manager
    db_manager = DatabaseManager(config)
    db_manager.connect()
    return db_manager
