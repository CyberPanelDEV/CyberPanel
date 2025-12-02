#!/usr/bin/env python3
"""
Insider Threat Detection Agent v2.0
Production-grade Host-based Intrusion Detection System

Features:
- Real-time monitoring of 10+ log sources
- File system monitoring (inotify)
- Process execution tracking (auditd)
- Network connection monitoring
- Behavioral analytics and anomaly detection
- Event correlation and deduplication
- Persistent queue with retry logic
- mTLS-secured communication
"""

import os
import sys
import re
import json
import time
import yaml
import hashlib
import logging
import sqlite3
import socket
import threading
import subprocess
import argparse
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Any, Optional
from collections import defaultdict, deque
from dataclasses import dataclass, asdict
import requests
from urllib3 import disable_warnings
from urllib3.exceptions import InsecureRequestWarning

# Optional dependencies (graceful degradation)
try:
    import pyinotify
    INOTIFY_AVAILABLE = True
except ImportError:
    INOTIFY_AVAILABLE = False
    print("Warning: pyinotify not available. File system monitoring disabled.")

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
    print("Warning: psutil not available. Advanced process monitoring disabled.")

################################################################################
# Configuration Management
################################################################################

class AgentConfig:
    """Configuration manager with YAML support and dynamic variable resolution"""

    def __init__(self, config_path: str = None):
        # Default to config.yaml in agent directory
        if config_path is None:
            # Try to find config.yaml relative to this file
            agent_dir = os.path.dirname(os.path.abspath(__file__))
            config_path = os.path.join(agent_dir, "config.yaml")
        self.config_path = config_path
        self.config = self._load_config()
        # Resolve dynamic variables after loading
        self.config = self._resolve_variables(self.config)

    def _resolve_variables(self, config: Dict) -> Dict:
        """Resolve dynamic variables in config values"""
        import socket
        
        # Get runtime values
        hostname = socket.gethostname()
        cwd = os.getcwd()
        home = os.path.expanduser('~')
        config_dir = os.path.dirname(os.path.abspath(self.config_path))
        
        # Get device name (from environment, config, or hostname)
        # Priority: ENVIRONMENT VARIABLE > CONFIG > HOSTNAME
        # Read from config first - this variable MUST be defined before any use
        device_name_from_config = config.get('device', {}).get('name', '')
        device_name_from_env = os.environ.get('DEVICE_NAME', '')
        
        # Determine final device name (env > config > hostname)
        if device_name_from_env and device_name_from_env.strip():
            final_device_name = device_name_from_env
        elif device_name_from_config and device_name_from_config.strip():
            final_device_name = device_name_from_config
        else:
            final_device_name = hostname
        
        # Log device name resolution for debugging
        logging.debug(f"Device name resolution: env={device_name_from_env}, config={device_name_from_config}, hostname={hostname}, final={final_device_name}")
        
        # Variables to substitute
        variables = {
            'HOSTNAME': hostname,
            'hostname': hostname,
            'DEVICE_NAME': final_device_name,
            'device_name': final_device_name,
            'CWD': cwd,
            'cwd': cwd,
            'HOME': home,
            'home': home,
            'CONFIG_DIR': config_dir,
            'config_dir': config_dir,
            'USER': os.environ.get('USER', os.environ.get('USERNAME', 'unknown')),
            'user': os.environ.get('USER', os.environ.get('USERNAME', 'unknown')),
        }
        
        def resolve_value(value):
            """Recursively resolve variables in config values"""
            if isinstance(value, str):
                # Replace ${VAR} or $VAR patterns (order matters - try ${VAR} first)
                for var_name, var_value in variables.items():
                    # Try ${VAR} format first (more specific)
                    value = value.replace(f'${{{var_name}}}', str(var_value))
                    # Then try $VAR format (but avoid replacing if it's part of ${VAR})
                    if f'${{{var_name}}}' not in value:
                        value = value.replace(f'${var_name}', str(var_value))
                return value
            elif isinstance(value, dict):
                return {k: resolve_value(v) for k, v in value.items()}
            elif isinstance(value, list):
                return [resolve_value(item) for item in value]
            else:
                return value
        
        resolved_config = resolve_value(config)
        
        # Update device name in resolved config if it was empty in original config
        if not device_name_from_config or not device_name_from_config.strip():
            if 'device' not in resolved_config:
                resolved_config['device'] = {}
            resolved_config['device']['name'] = final_device_name
        
        return resolved_config

    def _load_config(self) -> Dict:
        """Load configuration from YAML file"""
        if not os.path.exists(self.config_path):
            logging.warning(f"Config file {self.config_path} not found. Using defaults.")
            return self._default_config()

        try:
            with open(self.config_path, 'r') as f:
                config = yaml.safe_load(f)
                logging.info(f"Configuration loaded from {self.config_path}")
                return config
        except Exception as e:
            logging.error(f"Failed to load config: {e}. Using defaults.")
            return self._default_config()

    def _default_config(self) -> Dict:
        """Default configuration if YAML not available"""
        # Use dynamic paths
        default_queue_path = "/var/lib/insider-threat-agent/queue.db"
        if not (os.path.exists(os.path.dirname(default_queue_path)) or 
                os.access(os.path.dirname(os.path.dirname(default_queue_path)), os.W_OK)):
            default_queue_path = os.path.join(os.getcwd(), "queue.db")
        
        hostname = socket.gethostname()
        
        return {
            'server': {
                'url': 'https://192.168.1.5',
                'timeout': 30,
                'retry': {'max_attempts': 5, 'initial_backoff': 2},
                'mtls': {
                    'ca_cert': 'certs/ca.crt',
                    'client_cert': f'certs/clients/{hostname}/client.crt',
                    'client_key': f'certs/clients/{hostname}/client.key'
                }
            },
            'device': {'name': hostname},
            'detection': {
                'failed_auth': {'threshold': 3, 'window_seconds': 60},
                'failed_sudo': {'threshold': 3, 'window_seconds': 60},
                'critical_files': [
                    os.path.join('/', 'etc', 'passwd'),
                    os.path.join('/', 'etc', 'shadow'),
                    os.path.join('/', 'etc', 'sudoers'),
                    os.path.join('/', 'etc', 'ssh', 'sshd_config'),
                    os.path.join(os.path.expanduser('~root'), '.ssh', 'authorized_keys'),
                    os.path.join('/', 'etc', 'rsyslog.conf'),
                    os.path.join('/', 'etc', 'audit', 'auditd.conf')
                ]
            },
            'transmission': {
                'batch_size': 50, 
                'flush_interval': 5,
                'persistence': {
                    'queue_file': default_queue_path
                }
            },
            'logging': {'level': 'INFO', 'file': os.path.join(os.getcwd(), 'agent.log')}
        }

    def get(self, path: str, default=None):
        """Get config value by dot notation: 'detection.failed_auth.threshold'"""
        keys = path.split('.')
        value = self.config
        for key in keys:
            if isinstance(value, dict):
                value = value.get(key, {})
            else:
                return default
        return value if value != {} else default

################################################################################
# Event Data Structures
################################################################################

@dataclass
class SecurityEvent:
    """Structured security event"""
    timestamp: str
    device_name: str
    source_file: str
    event_type: str
    message: str
    user: str = ""
    pid: int = 0
    ppid: int = 0
    exe: str = ""
    path: str = ""
    dest_ip: str = ""
    dest_port: int = 0
    src_ip: str = ""
    severity: str = "low"
    detection_reasons: List[str] = None
    sha256: str = ""
    dest_hostname: str = ""
    process_tree: List[str] = None
    raw: Dict = None

    def __post_init__(self):
        if self.detection_reasons is None:
            self.detection_reasons = []
        if self.process_tree is None:
            self.process_tree = []
        if self.raw is None:
            self.raw = {}

    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        return {k: v for k, v in asdict(self).items() if v is not None}

################################################################################
# Persistent Queue with Retry Logic
################################################################################

class PersistentQueue:
    """SQLite-backed persistent queue for event transmission"""

    def __init__(self, db_path: str = None):
        # Use provided path or default to current directory if /var/lib not accessible
        if db_path is None:
            # Try system path first, fallback to local
            default_system_path = "/var/lib/insider-threat-agent/queue.db"
            if os.path.exists(os.path.dirname(default_system_path)) or os.access(os.path.dirname(os.path.dirname(default_system_path)), os.W_OK):
                db_path = default_system_path
            else:
                # Fallback to local directory
                db_path = os.path.join(os.getcwd(), "queue.db")
        
        self.db_path = db_path
        self.lock = threading.Lock()

        # Create directory if needed and ensure it's writable
        db_dir = os.path.dirname(db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
            # Ensure directory is writable
            if not os.access(db_dir, os.W_OK):
                # Try to use current directory instead
                db_path = os.path.join(os.getcwd(), "queue.db")
                self.db_path = db_path
                logging.warning(f"Original queue directory not writable, using: {db_path}")

        # If database exists, check if it's writable
        if os.path.exists(db_path):
            if not os.access(db_path, os.W_OK):
                # Database exists but is readonly - try to fix permissions or use new location
                try:
                    os.chmod(db_path, 0o644)
                except Exception as e:
                    logging.warning(f"Cannot fix permissions on {db_path}: {e}")
                    # Use a new location in current directory
                    db_path = os.path.join(os.getcwd(), "queue.db")
                    self.db_path = db_path
                    logging.warning(f"Using new queue location: {db_path}")

        # Connect to database
        try:
            self.conn = sqlite3.connect(db_path, check_same_thread=False)
            self._init_db()
        except sqlite3.OperationalError as e:
            if "readonly" in str(e).lower():
                # Database is readonly, try current directory
                db_path = os.path.join(os.getcwd(), "queue.db")
                self.db_path = db_path
                logging.warning(f"Database was readonly, using: {db_path}")
                self.conn = sqlite3.connect(db_path, check_same_thread=False)
                self._init_db()
            else:
                raise

    def _init_db(self):
        """Initialize queue table"""
        with self.lock:
            self.conn.execute('''
                CREATE TABLE IF NOT EXISTS event_queue (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event TEXT NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    retry_count INTEGER DEFAULT 0,
                    last_error TEXT,
                    severity TEXT
                )
            ''')
            self.conn.execute('CREATE INDEX IF NOT EXISTS idx_severity ON event_queue(severity)')
            self.conn.commit()

    def enqueue(self, event: Dict):
        """Add event to persistent queue"""
        with self.lock:
            self.conn.execute(
                'INSERT INTO event_queue (event, severity) VALUES (?, ?)',
                (json.dumps(event), event.get('severity', 'low'))
            )
            self.conn.commit()

    def dequeue_batch(self, batch_size: int = 50) -> List[Tuple[int, Dict]]:
        """Retrieve batch of events, prioritizing HIGH severity"""
        with self.lock:
            # Get HIGH severity first
            cursor = self.conn.execute(
                '''SELECT id, event FROM event_queue
                   WHERE severity = 'high' AND retry_count < 10
                   ORDER BY id LIMIT ?''',
                (batch_size // 2,)
            )
            high_rows = cursor.fetchall()

            # Fill rest with medium/low
            remaining = batch_size - len(high_rows)
            cursor = self.conn.execute(
                '''SELECT id, event FROM event_queue
                   WHERE severity != 'high' AND retry_count < 10
                   ORDER BY id LIMIT ?''',
                (remaining,)
            )
            other_rows = cursor.fetchall()

            all_rows = high_rows + other_rows
            return [(row[0], json.loads(row[1])) for row in all_rows]

    def remove(self, event_ids: List[int]):
        """Remove successfully sent events"""
        if not event_ids:
            return
        with self.lock:
            placeholders = ','.join('?' * len(event_ids))
            self.conn.execute(
                f'DELETE FROM event_queue WHERE id IN ({placeholders})',
                event_ids
            )
            self.conn.commit()

    def mark_retry(self, event_id: int, error: str):
        """Mark event for retry with exponential backoff"""
        with self.lock:
            self.conn.execute(
                '''UPDATE event_queue
                   SET retry_count = retry_count + 1, last_error = ?
                   WHERE id = ?''',
                (error, event_id)
            )
            self.conn.commit()

    def size(self) -> int:
        """Get queue size"""
        with self.lock:
            cursor = self.conn.execute('SELECT COUNT(*) FROM event_queue')
            return cursor.fetchone()[0]

################################################################################
# Event Enrichment
################################################################################

class EventEnricher:
    """Enrich events with additional context"""

    def __init__(self, config: AgentConfig):
        self.config = config
        self.dns_cache = {}
        self.hash_cache = {}

    def enrich(self, event: SecurityEvent) -> SecurityEvent:
        """Add enrichment fields to event"""

        # 1. Hash executables
        if self.config.get('enrichment.hash_executables', True) and event.exe:
            event.sha256 = self._hash_file(event.exe)

        # 2. Reverse DNS
        if self.config.get('enrichment.reverse_dns', True) and event.dest_ip:
            event.dest_hostname = self._reverse_dns(event.dest_ip)

        # 3. Process tree
        if self.config.get('enrichment.process_tree', True) and event.pid:
            event.process_tree = self._get_process_tree(event.pid)

        return event

    def _hash_file(self, filepath: str) -> str:
        """Calculate SHA256 of file with caching"""
        if filepath in self.hash_cache:
            return self.hash_cache[filepath]

        try:
            if not os.path.exists(filepath):
                return ""

            hasher = hashlib.sha256()
            with open(filepath, 'rb') as f:
                for chunk in iter(lambda: f.read(65536), b''):
                    hasher.update(chunk)

            file_hash = hasher.hexdigest()
            self.hash_cache[filepath] = file_hash
            return file_hash
        except Exception as e:
            logging.debug(f"Failed to hash {filepath}: {e}")
            return ""

    def _reverse_dns(self, ip: str) -> str:
        """Reverse DNS lookup with caching"""
        if ip in self.dns_cache:
            return self.dns_cache[ip]

        try:
            hostname = socket.gethostbyaddr(ip)[0]
            self.dns_cache[ip] = hostname
            return hostname
        except:
            return ""

    def _get_process_tree(self, pid: int) -> List[str]:
        """Get process ancestry"""
        if not PSUTIL_AVAILABLE:
            return []

        try:
            process = psutil.Process(pid)
            tree = []
            max_depth = self.config.get('enrichment.max_ancestors', 5)

            for i in range(max_depth):
                tree.append(f"{process.name()}({process.pid})")
                process = process.parent()
                if process is None:
                    break

            return tree
        except:
            return []

################################################################################
# Event Deduplication
################################################################################

class EventDeduplicator:
    """Deduplicate identical events within time window"""

    def __init__(self, config: AgentConfig):
        self.config = config
        self.seen_events = {}  # hash -> (timestamp, count)
        self.window = config.get('deduplication.window_seconds', 10)

    def should_send(self, event: SecurityEvent) -> Tuple[bool, int]:
        """
        Check if event should be sent
        Returns: (should_send, occurrence_count)
        """
        if not self.config.get('deduplication.enabled', True):
            return True, 1

        # Create hash of event based on configured fields
        hash_fields = self.config.get('deduplication.hash_fields',
                                      ['event_type', 'user', 'message', 'dest_ip'])
        event_dict = event.to_dict()
        hash_data = '|'.join(str(event_dict.get(f, '')) for f in hash_fields)
        event_hash = hashlib.md5(hash_data.encode()).hexdigest()

        now = datetime.now()

        # Clean old entries
        self._cleanup_old(now)

        # Check if we've seen this recently
        if event_hash in self.seen_events:
            last_time, count = self.seen_events[event_hash]

            # Within window - increment count but don't send
            if (now - last_time).total_seconds() < self.window:
                self.seen_events[event_hash] = (now, count + 1)
                return False, count + 1
            else:
                # Outside window - treat as new
                self.seen_events[event_hash] = (now, 1)
                return True, 1
        else:
            # First occurrence
            self.seen_events[event_hash] = (now, 1)
            return True, 1

    def _cleanup_old(self, now: datetime):
        """Remove entries outside window"""
        cutoff = now - timedelta(seconds=self.window * 2)
        to_remove = [h for h, (t, _) in self.seen_events.items() if t < cutoff]
        for h in to_remove:
            del self.seen_events[h]

################################################################################
# Detection Rules Engine
################################################################################

class DetectionEngine:
    """Rule-based detection with threshold tracking"""

    def __init__(self, config: AgentConfig):
        self.config = config
        self.state = defaultdict(deque)  # Track events over time windows
        self.lock = threading.Lock()

        # Compile regex patterns once
        self.dangerous_patterns = self._compile_patterns()

    def _compile_patterns(self) -> List[re.Pattern]:
        """Compile dangerous command patterns"""
        patterns = self.config.get('detection.dangerous_commands.patterns', [])
        if not patterns:
            patterns = [
                r'rm\s+-rf\s+/',
                r'dd\s+if=/dev/zero',
                r'mkfs\.',
                r':\(\)\{\s*:\|:\&\s*\};:',  # Fork bomb
                r'chmod\s+777\s+-R\s+/',
                r'curl.*\|.*bash',
                r'wget.*\|.*sh',
                r'python.*-c.*socket',
                r'bash\s+-i\s*>&\s*/dev/tcp',
                r'/bin/(bash|sh)\s+-c',
            ]
        return [re.compile(p, re.IGNORECASE) for p in patterns]

    def analyze(self, event: SecurityEvent) -> Tuple[str, List[str]]:
        """
        Analyze event and return (severity, detection_reasons)
        Returns: ('high'|'medium'|'low', ['reason1', 'reason2'])
        """
        reasons = []
        severity = 'low'

        with self.lock:
            # Rule 1: Failed authentication threshold
            if 'failed' in event.event_type.lower() or 'authentication' in event.event_type.lower():
                sev, reason = self._check_failed_auth_threshold(event)
                if reason:
                    reasons.append(reason)
                    severity = self._escalate_severity(severity, sev)

            # Rule 2: Dangerous command patterns
            if 'bash_history' in event.source_file or 'command' in event.event_type.lower():
                sev, reason = self._check_dangerous_commands(event)
                if reason:
                    reasons.append(reason)
                    severity = self._escalate_severity(severity, sev)

            # Rule 3: Privilege escalation
            if self._is_privilege_escalation(event):
                reasons.append("Privilege escalation detected")
                severity = self._escalate_severity(severity, 'high')

            # Rule 4: Rapid file operations (ransomware indicator)
            if event.event_type in ['file_delete', 'file_modify', 'file_rename']:
                sev, reason = self._check_rapid_file_ops(event)
                if reason:
                    reasons.append(reason)
                    severity = self._escalate_severity(severity, sev)

            # Rule 5: Security tool tampering
            if self._is_security_tampering(event):
                reasons.append("Security tool tampering detected")
                severity = self._escalate_severity(severity, 'high')

            # Rule 6: Root login
            if self._is_root_login(event):
                reasons.append("Root account login detected")
                severity = self._escalate_severity(severity, 'high')

            # Rule 7: Suspicious network activity
            if event.dest_ip:
                sev, reason = self._check_suspicious_network(event)
                if reason:
                    reasons.append(reason)
                    severity = self._escalate_severity(severity, sev)

            # Rule 8: Critical file modification
            if self._is_critical_file_modified(event):
                reasons.append(f"Critical file modified: {event.path}")
                severity = self._escalate_severity(severity, 'high')

        return severity, reasons

    def _check_failed_auth_threshold(self, event: SecurityEvent) -> Tuple[str, str]:
        """Check if failed auth attempts exceed threshold"""
        threshold = self.config.get('detection.failed_auth.threshold', 3)
        window = self.config.get('detection.failed_auth.window_seconds', 60)

        user = event.user or 'unknown'
        key = f"failed_auth_{user}"

        now = datetime.now()
        self.state[key].append(now)

        # Remove old events
        cutoff = now - timedelta(seconds=window)
        while self.state[key] and self.state[key][0] < cutoff:
            self.state[key].popleft()

        count = len(self.state[key])
        if count >= threshold:
            return 'high', f"Failed auth threshold exceeded: {count} attempts in {window}s for user {user}"

        return 'low', None

    def _check_dangerous_commands(self, event: SecurityEvent) -> Tuple[str, str]:
        """Check for dangerous command patterns"""
        message = event.message.lower()

        for pattern in self.dangerous_patterns:
            if pattern.search(message):
                return 'high', f"Dangerous command pattern detected: {pattern.pattern}"

        # Check for data exfiltration patterns
        exfil_keywords = ['scp', 'rsync', 'curl -X POST', 'wget --post', 'base64.*curl']
        for keyword in exfil_keywords:
            if keyword in message:
                return 'high', f"Potential data exfiltration command: {keyword}"

        return 'low', None

    def _is_privilege_escalation(self, event: SecurityEvent) -> bool:
        """Detect privilege escalation attempts"""
        message = event.message.lower()

        # Successful sudo from non-admin
        if 'sudo' in message and 'command' in message and event.user not in ['root', 'admin']:
            if 'incorrect password' not in message and 'failed' not in message:
                return True

        # setuid binary execution
        if 'setuid' in message or 'suid' in message:
            return True

        # Unexpected UID changes
        if event.raw and 'auid' in str(event.raw):
            # Check for AUID != UID (privilege change)
            pass

        return False

    def _check_rapid_file_ops(self, event: SecurityEvent) -> Tuple[str, str]:
        """Detect rapid file operations (ransomware indicator)"""
        threshold = self.config.get('detection.rapid_file_ops.threshold', 100)
        window = self.config.get('detection.rapid_file_ops.window_seconds', 10)

        key = f"file_ops_{event.user}"
        now = datetime.now()
        self.state[key].append(now)

        # Remove old events
        cutoff = now - timedelta(seconds=window)
        while self.state[key] and self.state[key][0] < cutoff:
            self.state[key].popleft()

        count = len(self.state[key])
        if count >= threshold:
            return 'high', f"Rapid file operations detected: {count} files in {window}s (possible ransomware)"

        return 'low', None

    def _is_security_tampering(self, event: SecurityEvent) -> bool:
        """Detect tampering with security tools"""
        message = event.message.lower()
        security_tools = ['auditd', 'rsyslog', 'fail2ban', 'ufw', 'iptables', 'firewall']

        for tool in security_tools:
            if tool in message:
                if any(word in message for word in ['stop', 'disable', 'kill', 'removed']):
                    return True

        return False

    def _is_root_login(self, event: SecurityEvent) -> bool:
        """Detect root account login"""
        message = event.message.lower()

        if event.user == 'root' or 'user root' in message or 'for root' in message:
            if 'session opened' in message or 'accepted password' in message or 'login' in message:
                return True

        return False

    def _check_suspicious_network(self, event: SecurityEvent) -> Tuple[str, str]:
        """Check for suspicious network activity"""
        # Check against blocklist
        blocklist = self.config.get('network_monitoring.blocklist_ips', [])
        for blocked_range in blocklist:
            if self._ip_in_range(event.dest_ip, blocked_range):
                return 'high', f"Connection to blocklisted IP: {event.dest_ip}"

        # Check suspicious ports
        suspicious_ports = self.config.get('network_monitoring.suspicious_ports.outbound', [])
        if event.dest_port in suspicious_ports:
            return 'medium', f"Connection to suspicious port: {event.dest_port}"

        return 'low', None

    def _is_critical_file_modified(self, event: SecurityEvent) -> bool:
        """Check if critical system file was modified"""
        # Get critical files from config or use defaults
        critical_files = self.config.get('detection.critical_files', [
            os.path.join('/', 'etc', 'passwd'),
            os.path.join('/', 'etc', 'shadow'),
            os.path.join('/', 'etc', 'sudoers'),
            os.path.join('/', 'etc', 'ssh', 'sshd_config'),
            os.path.join(os.path.expanduser('~root'), '.ssh', 'authorized_keys'),
            os.path.join('/', 'etc', 'rsyslog.conf'),
            os.path.join('/', 'etc', 'audit', 'auditd.conf')
        ])
        
        # Normalize paths for comparison
        event_path = os.path.normpath(event.path) if event.path else ""
        return any(os.path.normpath(cf) == event_path for cf in critical_files)

    def _ip_in_range(self, ip: str, range_str: str) -> bool:
        """Check if IP is in CIDR range (simple implementation)"""
        # Simple check - just prefix match for now
        if '/' in range_str:
            prefix = range_str.split('/')[0]
            return ip.startswith('.'.join(prefix.split('.')[:-1]))
        return ip == range_str

    def _escalate_severity(self, current: str, new: str) -> str:
        """Return higher severity"""
        levels = {'low': 0, 'medium': 1, 'high': 2}
        return new if levels.get(new, 0) > levels.get(current, 0) else current

################################################################################
# Log Parsers (Enhanced)
################################################################################

class LogParser:
    """Enhanced log parsing with comprehensive pattern matching"""

    @staticmethod
    def parse_auth_log(line: str, device_name: str, source_file: str = None) -> Optional[SecurityEvent]:
        """Parse auth.log entries"""
        source_file = source_file or "/var/log/auth.log"
        # SSH patterns
        ssh_failed = re.search(r'Failed password for (invalid user )?(\w+) from ([\d.]+)', line)
        if ssh_failed:
            return SecurityEvent(
                timestamp=datetime.now().isoformat(),
                device_name=device_name,
                source_file=source_file,
                event_type="ssh_authentication_failure",
                message=line,
                user=ssh_failed.group(2),
                src_ip=ssh_failed.group(3),
                raw={'raw_line': line}
            )

        # SSH successful
        ssh_success = re.search(r'Accepted password for (\w+) from ([\d.]+)', line)
        if ssh_success:
            return SecurityEvent(
                timestamp=datetime.now().isoformat(),
                device_name=device_name,
                source_file=source_file,
                event_type="ssh_authentication_success",
                message=line,
                user=ssh_success.group(1),
                src_ip=ssh_success.group(2),
                raw={'raw_line': line}
            )

        # Sudo attempts
        sudo_pattern = re.search(r'sudo:\s+(\w+)\s+:.*COMMAND=(.+)', line)
        if sudo_pattern:
            return SecurityEvent(
                timestamp=datetime.now().isoformat(),
                device_name=device_name,
                source_file=source_file,
                event_type="sudo_command",
                message=line,
                user=sudo_pattern.group(1),
                exe=sudo_pattern.group(2).split()[0] if sudo_pattern.group(2) else "",
                raw={'raw_line': line}
            )

        # Failed sudo
        if 'incorrect password' in line.lower() and 'sudo' in line.lower():
            user_match = re.search(r'sudo:\s+(\w+)', line)
            return SecurityEvent(
                timestamp=datetime.now().isoformat(),
                device_name=device_name,
                source_file=source_file,
                event_type="sudo_authentication_failure",
                message=line,
                user=user_match.group(1) if user_match else "unknown",
                raw={'raw_line': line}
            )

        # User session
        session_pattern = re.search(r'session (opened|closed) for user (\w+)', line)
        if session_pattern:
            return SecurityEvent(
                timestamp=datetime.now().isoformat(),
                device_name=device_name,
                source_file=source_file,
                event_type=f"user_session_{session_pattern.group(1)}",
                message=line,
                user=session_pattern.group(2),
                raw={'raw_line': line}
            )

        return None

    @staticmethod
    def parse_audit_log(line: str, device_name: str, source_file: str = None) -> Optional[SecurityEvent]:
        """Parse audit.log entries"""
        source_file = source_file or "/var/log/audit/audit.log"
        # EXECVE - process execution
        if 'type=EXECVE' in line:
            exe_match = re.search(r'a0="([^"]+)"', line)
            pid_match = re.search(r'pid=(\d+)', line)

            return SecurityEvent(
                timestamp=datetime.now().isoformat(),
                device_name=device_name,
                source_file=source_file,
                event_type="process_execution",
                message=line,
                exe=exe_match.group(1) if exe_match else "",
                pid=int(pid_match.group(1)) if pid_match else 0,
                raw={'raw_line': line}
            )

        # SYSCALL - system calls
        if 'type=SYSCALL' in line:
            syscall_match = re.search(r'syscall=(\d+)', line)
            uid_match = re.search(r'uid=(\d+)', line)

            # Detect setuid calls
            if syscall_match and syscall_match.group(1) in ['105', '106']:  # setuid/setgid
                return SecurityEvent(
                    timestamp=datetime.now().isoformat(),
                    device_name=device_name,
                    source_file=source_file,
                    event_type="privilege_change",
                    message=line,
                    raw={'raw_line': line}
                )

        return None

    @staticmethod
    def parse_syslog(line: str, device_name: str, source_file: str = None) -> Optional[SecurityEvent]:
        """Parse syslog entries"""
        source_file = source_file or "/var/log/syslog"
        # Package installation
        if 'apt' in line.lower() or 'dpkg' in line.lower():
            if 'install' in line.lower():
                return SecurityEvent(
                    timestamp=datetime.now().isoformat(),
                    device_name=device_name,
                    source_file=source_file,
                    event_type="package_installation",
                    message=line,
                    raw={'raw_line': line}
                )

        # Service changes
        if 'systemd' in line:
            if any(word in line.lower() for word in ['started', 'stopped', 'failed']):
                return SecurityEvent(
                    timestamp=datetime.now().isoformat(),
                    device_name=device_name,
                    source_file=source_file,
                    event_type="service_change",
                    message=line,
                    raw={'raw_line': line}
                )

        # Kernel messages
        if 'kernel:' in line:
            if any(word in line.lower() for word in ['oom', 'panic', 'segfault']):
                return SecurityEvent(
                    timestamp=datetime.now().isoformat(),
                    device_name=device_name,
                    source_file=source_file,
                    event_type="kernel_critical",
                    message=line,
                    raw={'raw_line': line}
                )

        return None

    @staticmethod
    def parse_bash_history(line: str, device_name: str, user: str, source_file: str = None) -> Optional[SecurityEvent]:
        """Parse bash history entries"""
        # Skip comments and empty lines
        if not line or line.startswith('#'):
            return None

        # Use provided source_file or construct from user
        if not source_file:
            if user == 'root':
                source_file = os.path.join(os.path.expanduser('~root'), '.bash_history')
            else:
                source_file = os.path.join(os.path.expanduser(f'~{user}'), '.bash_history')

        return SecurityEvent(
            timestamp=datetime.now().isoformat(),
            device_name=device_name,
            source_file=source_file,
            event_type="command_execution",
            message=line.strip(),
            user=user,
            raw={'command': line.strip()}
        )

    @staticmethod
    def parse_ufw_log(line: str, device_name: str, source_file: str = None) -> Optional[SecurityEvent]:
        """Parse UFW firewall logs"""
        source_file = source_file or "/var/log/ufw.log"
        # UFW format: [UFW BLOCK] IN=eth0 OUT= SRC=x.x.x.x DST=y.y.y.y PROTO=TCP SPT=xxx DPT=xxx
        if 'UFW' not in line:
            return None

        action = 'BLOCK' if 'BLOCK' in line else 'ALLOW'
        src_match = re.search(r'SRC=([\d.]+)', line)
        dst_match = re.search(r'DST=([\d.]+)', line)
        dpt_match = re.search(r'DPT=(\d+)', line)
        proto_match = re.search(r'PROTO=(\w+)', line)

        return SecurityEvent(
            timestamp=datetime.now().isoformat(),
            device_name=device_name,
            source_file=source_file,
            event_type=f"firewall_{action.lower()}",
            message=line,
            src_ip=src_match.group(1) if src_match else "",
            dest_ip=dst_match.group(1) if dst_match else "",
            dest_port=int(dpt_match.group(1)) if dpt_match else 0,
            raw={'raw_line': line, 'protocol': proto_match.group(1) if proto_match else ""}
        )

################################################################################
# File System Monitor (inotify)
################################################################################

class FileSystemMonitor:
    """Monitor file system changes using inotify"""

    def __init__(self, config: AgentConfig, event_callback):
        self.config = config
        self.callback = event_callback
        self.enabled = INOTIFY_AVAILABLE and config.get('filesystem_monitoring.enabled', True)

        if not self.enabled:
            logging.warning("File system monitoring disabled (inotify not available or disabled in config)")
            return

        self.wm = pyinotify.WatchManager()
        self.notifier = None

    def start(self):
        """Start monitoring configured paths"""
        if not self.enabled:
            return

        watch_paths = self.config.get('filesystem_monitoring.watch_paths', [])
        device_name = self.config.get('device.name', socket.gethostname())

        for watch_config in watch_paths:
            path = watch_config['path']
            if not os.path.exists(path):
                logging.warning(f"Watch path does not exist: {path}")
                continue

            recursive = watch_config.get('recursive', False)
            events = self._parse_events(watch_config.get('events', []))

            try:
                if recursive:
                    self.wm.add_watch(path, events, rec=True, auto_add=True)
                else:
                    self.wm.add_watch(path, events)
                logging.info(f"Watching {path} (recursive={recursive})")
            except Exception as e:
                logging.error(f"Failed to watch {path}: {e}")

        # Create event handler
        handler = InotifyEventHandler(self.callback, device_name, self.config)
        self.notifier = pyinotify.Notifier(self.wm, handler)

        # Start in thread
        thread = threading.Thread(target=self.notifier.loop, daemon=True, name="FSMonitor")
        thread.start()
        logging.info("File system monitoring started")

    def _parse_events(self, event_list: List[str]) -> int:
        """Convert event names to inotify masks"""
        mask = 0
        event_map = {
            'modify': pyinotify.IN_MODIFY,
            'create': pyinotify.IN_CREATE,
            'delete': pyinotify.IN_DELETE,
            'move': pyinotify.IN_MOVED_TO | pyinotify.IN_MOVED_FROM,
            'attrib': pyinotify.IN_ATTRIB,
        }
        for event in event_list:
            mask |= event_map.get(event, 0)
        return mask

class InotifyEventHandler(pyinotify.ProcessEvent):
    """Handle inotify events"""

    def __init__(self, callback, device_name: str, config: AgentConfig):
        super().__init__()
        self.callback = callback
        self.device_name = device_name
        self.config = config

    def process_default(self, event):
        """Process all file system events"""
        # Determine event type
        if event.mask & pyinotify.IN_CREATE:
            event_type = 'file_create'
        elif event.mask & pyinotify.IN_DELETE:
            event_type = 'file_delete'
        elif event.mask & pyinotify.IN_MODIFY:
            event_type = 'file_modify'
        elif event.mask & pyinotify.IN_MOVED_TO:
            event_type = 'file_move_to'
        elif event.mask & pyinotify.IN_MOVED_FROM:
            event_type = 'file_move_from'
        else:
            event_type = 'file_event'

        sec_event = SecurityEvent(
            timestamp=datetime.now().isoformat(),
            device_name=self.device_name,
            source_file="inotify",
            event_type=event_type,
            message=f"File system event: {event.maskname} on {event.pathname}",
            path=event.pathname,
            raw={'mask': event.mask, 'maskname': event.maskname}
        )

        self.callback(sec_event)

################################################################################
# Network Monitor
################################################################################

class NetworkMonitor:
    """Monitor network connections"""

    def __init__(self, config: AgentConfig, event_callback):
        self.config = config
        self.callback = event_callback
        self.enabled = PSUTIL_AVAILABLE and config.get('network_monitoring.enabled', True)
        self.device_name = config.get('device.name', socket.gethostname())
        self.known_connections = set()
        self.running = False

    def start(self):
        """Start network monitoring"""
        if not self.enabled:
            logging.warning("Network monitoring disabled")
            return

        self.running = True
        thread = threading.Thread(target=self._monitor_loop, daemon=True, name="NetMonitor")
        thread.start()
        logging.info("Network monitoring started")

    def stop(self):
        """Stop monitoring"""
        self.running = False

    def _monitor_loop(self):
        """Continuous monitoring loop"""
        poll_interval = self.config.get('network_monitoring.poll_interval', 30)

        while self.running:
            try:
                self._check_connections()
            except Exception as e:
                logging.error(f"Network monitoring error: {e}")

            time.sleep(poll_interval)

    def _check_connections(self):
        """Check for new network connections"""
        if not PSUTIL_AVAILABLE:
            return

        connections = psutil.net_connections(kind='inet')

        for conn in connections:
            if conn.status != 'ESTABLISHED':
                continue

            # Create connection identifier
            conn_id = f"{conn.laddr.ip}:{conn.laddr.port}->{conn.raddr.ip if conn.raddr else 'none'}:{conn.raddr.port if conn.raddr else 0}"

            # Skip if we've seen this
            if conn_id in self.known_connections:
                continue

            self.known_connections.add(conn_id)

            # Create event
            event = SecurityEvent(
                timestamp=datetime.now().isoformat(),
                device_name=self.device_name,
                source_file="network_monitor",
                event_type="network_connection",
                message=f"New network connection: {conn_id}",
                src_ip=conn.laddr.ip,
                dest_ip=conn.raddr.ip if conn.raddr else "",
                dest_port=conn.raddr.port if conn.raddr else 0,
                pid=conn.pid,
                raw={'status': conn.status, 'family': str(conn.family)}
            )

            self.callback(event)

################################################################################
# Log Tailer (Enhanced)
################################################################################

class LogTailer:
    """Tail log files with rotation support"""

    def __init__(self, log_path: str, log_type: str, device_name: str, callback):
        self.log_path = log_path
        self.log_type = log_type
        self.device_name = device_name
        self.callback = callback
        self.process = None
        self.running = False

    def start(self):
        """Start tailing log file"""
        if not os.path.exists(self.log_path):
            logging.warning(f"Log file does not exist: {self.log_path}")
            return

        self.running = True
        thread = threading.Thread(target=self._tail_loop, daemon=True, name=f"Tail-{self.log_type}")
        thread.start()
        logging.info(f"Started tailing {self.log_path}")

    def _tail_loop(self):
        """Tail file using tail -F command"""
        try:
            self.process = subprocess.Popen(
                ['tail', '-F', '-n', '0', self.log_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True
            )

            for line in iter(self.process.stdout.readline, ''):
                if not self.running:
                    break

                line = line.strip()
                if not line:
                    continue

                # Parse line based on log type
                event = self._parse_line(line)
                if event:
                    self.callback(event)

        except Exception as e:
            logging.error(f"Error tailing {self.log_path}: {e}")
        finally:
            if self.process:
                self.process.terminate()

    def _parse_line(self, line: str) -> Optional[SecurityEvent]:
        """Parse log line based on type"""
        # Pass the actual log path as source_file
        if self.log_type == 'auth':
            return LogParser.parse_auth_log(line, self.device_name, self.log_path)
        elif self.log_type == 'audit':
            return LogParser.parse_audit_log(line, self.device_name, self.log_path)
        elif self.log_type == 'syslog':
            return LogParser.parse_syslog(line, self.device_name, self.log_path)
        elif self.log_type == 'ufw':
            return LogParser.parse_ufw_log(line, self.device_name, self.log_path)
        else:
            # Generic event
            return SecurityEvent(
                timestamp=datetime.now().isoformat(),
                device_name=self.device_name,
                source_file=self.log_path,
                event_type=self.log_type,
                message=line,
                raw={'raw_line': line}
            )

    def stop(self):
        """Stop tailing"""
        self.running = False
        if self.process:
            self.process.terminate()

################################################################################
# Bash History Monitor
################################################################################

class BashHistoryMonitor:
    """Monitor bash history files for all users"""

    def __init__(self, config: AgentConfig, event_callback):
        self.config = config
        self.callback = event_callback
        self.device_name = config.get('device.name', socket.gethostname())
        self.running = False
        self.seen_commands = {}  # user -> set of seen commands

    def start(self):
        """Start monitoring bash history"""
        if not self.config.get('log_sources.bash_history.enabled', True):
            return

        self.running = True
        thread = threading.Thread(target=self._monitor_loop, daemon=True, name="BashHistory")
        thread.start()
        logging.info("Bash history monitoring started")

    def _monitor_loop(self):
        """Periodically scan bash history files"""
        scan_interval = self.config.get('log_sources.bash_history.scan_interval', 60)
        users = self.config.get('log_sources.bash_history.users', ['root', 'kali'])

        while self.running:
            for user in users:
                self._scan_user_history(user)

            time.sleep(scan_interval)

    def _scan_user_history(self, user: str):
        """Scan bash history for specific user"""
        # Build dynamic paths using os.path.join and os.path.expanduser
        if user == 'root':
            history_paths = [
                os.path.join(os.path.expanduser('~root'), '.bash_history'),
                os.path.join('/', 'root', '.bash_history')  # Fallback
            ]
        else:
            history_paths = [
                os.path.join(os.path.expanduser(f'~{user}'), '.bash_history'),
                os.path.join('/', 'home', user, '.bash_history')  # Fallback
            ]

        for history_path in history_paths:
            if not history_path or not os.path.exists(history_path):
                continue

            try:
                with open(history_path, 'r') as f:
                    commands = f.readlines()

                # Initialize seen set for user
                if user not in self.seen_commands:
                    self.seen_commands[user] = set(commands)
                    continue  # Skip first scan (don't report all existing commands)

                # Find new commands
                for cmd in commands:
                    cmd = cmd.strip()
                    if cmd and cmd not in self.seen_commands[user]:
                        self.seen_commands[user].add(cmd)

                        # Create event with actual source file path
                        event = LogParser.parse_bash_history(cmd, self.device_name, user, history_path)
                        if event:
                            self.callback(event)

            except Exception as e:
                logging.debug(f"Failed to read {history_path}: {e}")

################################################################################
# Main Agent Class
################################################################################

class InsiderThreatAgent:
    """Main agent orchestrating all monitoring components"""

    def __init__(self, config_path: str = None, test_mode: bool = False, debug: bool = False):
        # Default to config.yaml in agent directory
        if config_path is None:
            # Try to find config.yaml relative to this file
            agent_dir = os.path.dirname(os.path.abspath(__file__))
            config_path = os.path.join(agent_dir, "config.yaml")
        # Load configuration
        self.config = AgentConfig(config_path)
        self.test_mode = test_mode
        self.debug = debug

        # Setup logging
        self._setup_logging()

        # Initialize components
        # Get device name (environment > config > hostname)
        # Note: When using sudo, use 'sudo -E' to preserve environment variables
        device_name = os.environ.get('DEVICE_NAME', '')
        if not device_name:
            device_name = self.config.get('device.name', '')
        if not device_name or not device_name.strip():
            device_name = socket.gethostname()
        self.device_name = device_name
        
        # Log device name resolution for debugging
        if self.debug:
            logging.debug(f"Device name: {self.device_name} (env={os.environ.get('DEVICE_NAME', 'not set')}, config={self.config.get('device.name', 'empty')}, hostname={socket.gethostname()})")
        
        # Log device name for debugging
        logging.debug(f"Device name resolved: {self.device_name} (env DEVICE_NAME={os.environ.get('DEVICE_NAME', 'not set')})")
        
        # Get queue path from config, with intelligent fallback
        queue_path = self.config.get('transmission.persistence.queue_file')
        if not queue_path:
            # Try system path, fallback to local
            default_system_path = "/var/lib/insider-threat-agent/queue.db"
            if os.path.exists(os.path.dirname(default_system_path)) or os.access(os.path.dirname(os.path.dirname(default_system_path)), os.W_OK):
                queue_path = default_system_path
            else:
                queue_path = os.path.join(os.getcwd(), "queue.db")
        
        self.queue = PersistentQueue(queue_path)
        self.enricher = EventEnricher(self.config)
        self.deduplicator = EventDeduplicator(self.config)
        self.detector = DetectionEngine(self.config)

        # Monitoring components
        self.log_tailers = []
        self.fs_monitor = None
        self.net_monitor = None
        self.bash_monitor = None

        # mTLS client
        self.session = self._create_mtls_session()
        self.server_url = self.config.get('server.url', 'https://192.168.1.8')

        # Statistics
        self.stats = {
            'events_processed': 0,
            'events_sent': 0,
            'events_queued': 0,
            'high_severity': 0,
            'medium_severity': 0,
            'low_severity': 0
        }

        self.running = False

    def _setup_logging(self):
        """Configure logging"""
        log_level = self.config.get('logging.level', 'INFO')
        log_file = self.config.get('logging.file', 'agent.log')

        if self.debug:
            log_level = 'DEBUG'

        # Clear any existing handlers to avoid conflicts
        logging.root.handlers = []

        logging.basicConfig(
            level=getattr(logging, log_level),
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler(sys.stdout)
            ],
            force=True  # Force reconfiguration
        )

        # Reduce noise from urllib3
        logging.getLogger('urllib3').setLevel(logging.WARNING)

    def _resolve_cert_path(self, cert_path: str) -> str:
        """Resolve certificate path - try multiple locations"""
        if not cert_path:
            return None
        
        # Expand ~ if present
        if cert_path.startswith('~'):
            cert_path = os.path.expanduser(cert_path)
        
        # If absolute path, use as-is
        if os.path.isabs(cert_path):
            if os.path.exists(cert_path):
                return cert_path
            return cert_path
        
        # Try multiple base directories
        script_dir = os.path.dirname(os.path.abspath(__file__))
        config_dir = os.path.dirname(os.path.abspath(self.config.config_path))
        parent_dir = os.path.dirname(script_dir)  # Parent of agent/ directory
        
        base_dirs = [
            os.getcwd(),  # Current working directory
            config_dir,  # Config file directory
            script_dir,  # Script directory (agent/)
            parent_dir,  # Parent directory (root, where certs/ usually is)
        ]
        
        for base in base_dirs:
            full_path = os.path.join(base, cert_path)
            if os.path.exists(full_path):
                return os.path.abspath(full_path)
        
        # Return original path
        return cert_path

    def _is_ip_address(self, hostname: str) -> bool:
        """Check if hostname is an IP address"""
        try:
            # Remove protocol prefix
            host = hostname.replace('https://', '').replace('http://', '').split(':')[0].split('/')[0]
            socket.inet_aton(host)
            return True
        except (socket.error, ValueError):
            return False

    def _create_mtls_session(self) -> requests.Session:
        """Create mTLS-enabled requests session"""
        session = requests.Session()

        ca_cert = self.config.get('server.mtls.ca_cert')
        client_cert = self.config.get('server.mtls.client_cert')
        client_key = self.config.get('server.mtls.client_key')
        server_url = self.config.get('server.url', '')

        if ca_cert and client_cert and client_key:
            # Resolve paths
            resolved_ca = self._resolve_cert_path(ca_cert)
            resolved_client_cert = self._resolve_cert_path(client_cert)
            resolved_client_key = self._resolve_cert_path(client_key)
            
            # If certificates not found, try alternative device names
            if not os.path.exists(resolved_client_cert) or not os.path.exists(resolved_client_key):
                # Try with current device_name (might be different from config resolution)
                if 'clients' in client_cert and '${' in client_cert:
                    # Try replacing device name in path with actual device_name
                    alt_client_cert = client_cert.replace('${DEVICE_NAME}', self.device_name).replace('${device_name}', self.device_name)
                    alt_client_key = client_key.replace('${DEVICE_NAME}', self.device_name).replace('${device_name}', self.device_name)
                    alt_resolved_cert = self._resolve_cert_path(alt_client_cert)
                    alt_resolved_key = self._resolve_cert_path(alt_client_key)
                    if os.path.exists(alt_resolved_cert) and os.path.exists(alt_resolved_key):
                        resolved_client_cert = alt_resolved_cert
                        resolved_client_key = alt_resolved_key
                        logging.info(f"Found certificates using device name: {self.device_name}")
                
                # Also try common alternative device names
                if not os.path.exists(resolved_client_cert):
                    alternatives = [os.environ.get('DEVICE_NAME', ''), 'YOUSSEF', socket.gethostname()]
                    for alt_name in alternatives:
                        if alt_name and alt_name != self.device_name:
                            alt_path = client_cert.replace('${DEVICE_NAME}', alt_name).replace('${device_name}', alt_name)
                            alt_resolved = self._resolve_cert_path(alt_path)
                            if os.path.exists(alt_resolved):
                                resolved_client_cert = alt_resolved
                                resolved_client_key = self._resolve_cert_path(client_key.replace('${DEVICE_NAME}', alt_name).replace('${device_name}', alt_name))
                                logging.info(f"Found certificates using alternative device name: {alt_name}")
                                break
            
            if os.path.exists(resolved_ca) and os.path.exists(resolved_client_cert) and os.path.exists(resolved_client_key):
                session.cert = (resolved_client_cert, resolved_client_key)
                
                # Check if server URL is an IP address
                # If so, disable hostname verification (certificates are usually issued for hostnames)
                if self._is_ip_address(server_url):
                    logging.info("Server URL is an IP address - disabling hostname verification")
                    session.verify = False  # Disable hostname verification for IP addresses
                    disable_warnings(InsecureRequestWarning)
                else:
                    session.verify = resolved_ca  # Use CA cert for hostname verification
                
                logging.info(f"mTLS session configured with certificates")
                logging.debug(f"  CA: {resolved_ca}")
                logging.debug(f"  Client Cert: {resolved_client_cert}")
                logging.debug(f"  Client Key: {resolved_client_key}")
            else:
                logging.warning("mTLS cert files not found, using insecure connection")
                logging.warning(f"  CA: {resolved_ca} (exists: {os.path.exists(resolved_ca) if resolved_ca else False})")
                logging.warning(f"  Client Cert: {resolved_client_cert} (exists: {os.path.exists(resolved_client_cert) if resolved_client_cert else False})")
                logging.warning(f"  Client Key: {resolved_client_key} (exists: {os.path.exists(resolved_client_key) if resolved_client_key else False})")
                session.verify = False
                disable_warnings(InsecureRequestWarning)
        else:
            logging.warning("mTLS not configured, using insecure connection")
            session.verify = False
            disable_warnings(InsecureRequestWarning)

        return session

    def start(self):
        """Start all monitoring components"""
        logging.info("=" * 60)
        logging.info("Starting Insider Threat Detection Agent v2.0")
        logging.info(f"Device: {self.device_name}")
        logging.info(f"Server: {self.server_url}")
        logging.info(f"Test Mode: {self.test_mode}")
        logging.info("=" * 60)

        self.running = True

        # 1. Start log tailers
        self._start_log_tailers()

        # 2. Start file system monitor
        if self.config.get('features.inotify_monitoring', True):
            self.fs_monitor = FileSystemMonitor(self.config, self.handle_event)
            self.fs_monitor.start()

        # 3. Start network monitor
        if self.config.get('features.network_monitoring', True):
            self.net_monitor = NetworkMonitor(self.config, self.handle_event)
            self.net_monitor.start()

        # 4. Start bash history monitor
        self.bash_monitor = BashHistoryMonitor(self.config, self.handle_event)
        self.bash_monitor.start()

        # 5. Start transmission thread
        transmission_thread = threading.Thread(target=self._transmission_loop, daemon=True, name="Transmission")
        transmission_thread.start()

        logging.info("All monitoring components started")
        logging.info("Press Ctrl+C to stop")

        # Main loop
        try:
            while self.running:
                time.sleep(1)

                # Print stats periodically
                if self.stats['events_processed'] > 0 and self.stats['events_processed'] % 100 == 0:
                    self._print_stats()

        except KeyboardInterrupt:
            logging.info("Shutdown requested")
            self.stop()

    def _start_log_tailers(self):
        """Start all configured log tailers"""
        log_sources = self.config.get('log_sources', {})

        for source_name, source_config in log_sources.items():
            if not isinstance(source_config, dict):
                continue

            if not source_config.get('enabled', True):
                continue

            log_path = source_config.get('path')
            if not log_path:
                continue

            # Check if file exists or if fallback is enabled
            if not os.path.exists(log_path):
                if source_config.get('fallback_enabled', False):
                    logging.info(f"Log file {log_path} not found, skipping (fallback enabled)")
                    continue
                else:
                    logging.warning(f"Log file {log_path} not found")
                    continue

            log_type = source_config.get('parse_format', source_name)
            tailer = LogTailer(log_path, log_type, self.device_name, self.handle_event)
            tailer.start()
            self.log_tailers.append(tailer)

    def handle_event(self, event: SecurityEvent):
        """Handle incoming security event"""
        try:
            self.stats['events_processed'] += 1

            # 1. Enrich event
            event = self.enricher.enrich(event)

            # 2. Run detection
            severity, reasons = self.detector.analyze(event)
            event.severity = severity
            if reasons:
                event.detection_reasons.extend(reasons)

            # Update stats
            self.stats[f'{severity}_severity'] += 1

            # 3. Check deduplication
            should_send, count = self.deduplicator.should_send(event)

            if not should_send:
                logging.debug(f"Event deduplicated (count={count}): {event.event_type}")
                return

            # 4. Queue event
            event_dict = event.to_dict()
            event_dict['dedup_count'] = count if count > 1 else None

            self.queue.enqueue(event_dict)
            self.stats['events_queued'] += 1
            
            # Log that event was queued
            if self.debug or severity in ['high', 'medium']:
                logging.info(f"Event queued [{severity.upper()}] {event.event_type}: {event.message[:100]} (queue size: {self.queue.size()})")

            # 5. Immediate alert for HIGH severity
            if severity == 'high' and self.config.get('alerting.enabled', True):
                self._send_immediate_alert(event_dict)

            # Log interesting events
            if severity in ['high', 'medium'] or self.debug:
                logging.info(f"[{severity.upper()}] {event.event_type}: {event.message[:100]}")

        except Exception as e:
            logging.error(f"Error handling event: {e}", exc_info=True)

    def _transmission_loop(self):
        """Periodically send queued events to server"""
        flush_interval = self.config.get('transmission.flush_interval', 5)
        batch_size = self.config.get('transmission.batch_size', 50)
        last_log_time = time.time()
        log_interval = 60  # Log status every 60 seconds if no events

        logging.info(f"Transmission loop started (flush_interval={flush_interval}s, batch_size={batch_size})")

        while self.running:
            try:
                # Get batch from queue
                batch = self.queue.dequeue_batch(batch_size)
                queue_size = self.queue.size()

                if not batch:
                    # Log status periodically when idle
                    current_time = time.time()
                    if current_time - last_log_time >= log_interval:
                        if queue_size > 0:
                            logging.info(f"Transmission loop active - Queue size: {queue_size} events waiting")
                        last_log_time = current_time
                    time.sleep(flush_interval)
                    continue

                # Send batch
                event_ids = [item[0] for item in batch]
                events = [item[1] for item in batch]

                logging.info(f"Attempting to send {len(events)} events to server (queue size: {queue_size})")
                success = self._send_events(events)

                if success:
                    self.queue.remove(event_ids)
                    self.stats['events_sent'] += len(events)
                    logging.info(f"✓ Successfully sent {len(events)} events to server")
                    last_log_time = time.time()
                else:
                    # Mark for retry
                    for event_id in event_ids:
                        self.queue.mark_retry(event_id, "HTTP request failed")
                    logging.warning(f"✗ Failed to send {len(events)} events, will retry (queue size: {self.queue.size()})")

                time.sleep(flush_interval)

            except Exception as e:
                logging.error(f"Transmission error: {e}", exc_info=True)
                time.sleep(flush_interval)

    def _transform_event_for_server(self, event: Dict) -> Dict:
        """Transform agent event format to server-expected format"""
        # Map agent fields to server fields
        transformed = {
            'username': event.get('user', 'unknown'),
            'event_type': event.get('event_type', 'system_event'),
            'details': event.get('message', event.get('details', '')),
            'severity': event.get('severity', 'low'),
            'device_name': event.get('device_name', self.device_name),
        }
        
        # Include additional fields that might be useful
        if event.get('raw'):
            transformed['raw'] = event.get('raw')
        
        # Include agent identifier
        transformed['agent'] = f"agent_v2-{self.device_name}"
        
        # Include other relevant fields
        if event.get('source_file'):
            transformed['source_file'] = event.get('source_file')
        if event.get('pid'):
            transformed['pid'] = event.get('pid')
        if event.get('exe'):
            transformed['exe'] = event.get('exe')
        if event.get('path'):
            transformed['path'] = event.get('path')
        if event.get('dest_ip'):
            transformed['dest_ip'] = event.get('dest_ip')
        if event.get('dest_port'):
            transformed['dest_port'] = event.get('dest_port')
        if event.get('src_ip'):
            transformed['src_ip'] = event.get('src_ip')
        if event.get('detection_reasons'):
            transformed['detection_reasons'] = event.get('detection_reasons')
        if event.get('sha256'):
            transformed['sha256'] = event.get('sha256')
        if event.get('timestamp'):
            transformed['timestamp'] = event.get('timestamp')
        
        return transformed

    def _send_events(self, events: List[Dict]) -> bool:
        """Send events to server via mTLS"""
        url = f"{self.server_url}/api/logs"
        timeout = self.config.get('server.timeout', 30)

        try:
            for event in events:
                # Transform event to match server's expected format
                transformed_event = self._transform_event_for_server(event)
                
                response = self.session.post(url, json=transformed_event, timeout=timeout)

                if response.status_code not in [200, 201]:
                    logging.warning(f"Server returned {response.status_code}: {response.text[:200]}")
                    logging.debug(f"Failed event: {transformed_event}")
                    return False
                else:
                    logging.debug(f"Successfully sent event: {transformed_event.get('event_type')}")

            return True

        except requests.exceptions.RequestException as e:
            logging.error(f"Network error sending events: {e}")
            return False
        except Exception as e:
            logging.error(f"Error sending events: {e}", exc_info=True)
            return False

    def _send_immediate_alert(self, event: Dict):
        """Send immediate alert for HIGH severity events"""
        alert_endpoint = self.config.get('alerting.alert_endpoint', '/api/alerts')
        url = f"{self.server_url}{alert_endpoint}"

        # Transform event for alert endpoint (same format as logs)
        transformed_event = self._transform_event_for_server(event)
        
        alert = {
            'urgent': True,
            'severity': transformed_event.get('severity', 'high'),
            'event': transformed_event,
            'timestamp': datetime.now().isoformat()
        }

        try:
            response = self.session.post(url, json=transformed_event, timeout=10)
            if response.status_code in [200, 201]:
                logging.info(f"HIGH severity alert sent: {transformed_event.get('event_type')}")
            else:
                logging.warning(f"Alert failed: {response.status_code} - {response.text[:200]}")
        except Exception as e:
            logging.error(f"Failed to send alert: {e}")

    def _print_stats(self):
        """Print current statistics"""
        logging.info("=" * 60)
        logging.info("STATISTICS:")
        logging.info(f"  Events Processed: {self.stats['events_processed']}")
        logging.info(f"  Events Sent: {self.stats['events_sent']}")
        logging.info(f"  Queue Size: {self.queue.size()}")
        logging.info(f"  HIGH: {self.stats['high_severity']} | MEDIUM: {self.stats['medium_severity']} | LOW: {self.stats['low_severity']}")
        logging.info("=" * 60)

    def stop(self):
        """Stop all monitoring"""
        logging.info("Stopping agent...")
        self.running = False

        # Stop tailers
        for tailer in self.log_tailers:
            tailer.stop()

        # Stop monitors
        if self.net_monitor:
            self.net_monitor.stop()

        # Final stats
        self._print_stats()

        logging.info("Agent stopped")

################################################################################
# Test Mode / Simulation
################################################################################

def run_test_mode():
    """Run agent in test/simulation mode"""
    # Configure logging first before using it
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[logging.StreamHandler(sys.stdout)],
        force=True  # Override any existing configuration
    )

    logging.info("=" * 60)
    logging.info("RUNNING IN TEST MODE")
    logging.info("=" * 60)

    agent = InsiderThreatAgent(test_mode=True, debug=True)
    
    # Start transmission loop to send queued events
    agent.running = True
    transmission_thread = threading.Thread(target=agent._transmission_loop, daemon=True, name="Transmission")
    transmission_thread.start()
    logging.info("Transmission loop started for test mode")

    # Generate synthetic events
    # Use dynamic paths
    auth_log_path = agent.config.get('log_sources.auth.path', '/var/log/auth.log')
    bash_history_path = os.path.join(os.path.expanduser('~'), '.bash_history')
    
    test_events = [
        # Failed SSH
        SecurityEvent(
            timestamp=datetime.now().isoformat(),
            device_name=agent.device_name,
            source_file=auth_log_path,
            event_type="ssh_authentication_failure",
            message="Failed password for invalid user admin from 192.168.1.100",
            user="admin",
            src_ip="192.168.1.100"
        ),
        # Sudo attempt
        SecurityEvent(
            timestamp=datetime.now().isoformat(),
            device_name=agent.device_name,
            source_file=auth_log_path,
            event_type="sudo_command",
            message="sudo: testuser : COMMAND=/bin/bash",
            user="testuser",
            exe="/bin/bash"
        ),
        # Dangerous command
        SecurityEvent(
            timestamp=datetime.now().isoformat(),
            device_name=agent.device_name,
            source_file=bash_history_path,
            event_type="command_execution",
            message="rm -rf /tmp/test",
            user="testuser"
        ),
    ]

    logging.info("Generating test events...")
    for event in test_events:
        agent.handle_event(event)
        time.sleep(0.5)

    logging.info("Test events generated. Waiting for transmission...")
    
    # Wait a bit for transmission to process
    time.sleep(10)  # Wait for transmission loop to send events
    
    agent._print_stats()
    
    # Check if events were sent
    if agent.stats['events_sent'] > 0:
        logging.info(f"✓ Successfully sent {agent.stats['events_sent']} events to server")
    else:
        logging.warning(f"⚠ No events sent. Queue size: {agent.queue.size()}")
        logging.warning("Check server connectivity and certificate configuration")
    
    agent.running = False

################################################################################
# Main Entry Point
################################################################################

def main():
    parser = argparse.ArgumentParser(description='Insider Threat Detection Agent v2.0')
    # Default config path relative to agent directory
    agent_dir = os.path.dirname(os.path.abspath(__file__))
    default_config = os.path.join(agent_dir, 'config.yaml')
    parser.add_argument('--config', default=default_config, help='Config file path')
    parser.add_argument('--test-mode', action='store_true', help='Run in test/simulation mode')
    parser.add_argument('--debug', action='store_true', help='Enable debug logging')
    parser.add_argument('--simulate', action='store_true', help='Generate synthetic events')

    args = parser.parse_args()

    if args.test_mode or args.simulate:
        run_test_mode()
    else:
        agent = InsiderThreatAgent(args.config, debug=args.debug)
        agent.start()

if __name__ == "__main__":
    main()
