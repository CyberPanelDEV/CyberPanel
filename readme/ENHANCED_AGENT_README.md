# Enhanced Insider Threat Detection Agent

**Production-grade Host-based Intrusion Detection System (HIDS) for Linux**

## Overview

This agent transforms basic log monitoring into a comprehensive security monitoring solution with:
- Real-time monitoring of 10+ log sources
- File system monitoring via inotify
- Process execution tracking via auditd
- Network connection monitoring
- Behavioral analytics and anomaly detection
- Intelligent event correlation and deduplication
- Automatic severity classification
- Persistent queue with retry logic
- mTLS-secured communication

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Enhanced Agent Core                       │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │  Log Tailing │  │   inotify    │  │    Audit     │      │
│  │   Monitors   │  │  FS Monitor  │  │   Monitor    │      │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘      │
│         │                  │                  │               │
│         └──────────────────┴──────────────────┘              │
│                           │                                   │
│                  ┌────────▼─────────┐                        │
│                  │  Event Parser    │                        │
│                  │   & Enrichment   │                        │
│                  └────────┬─────────┘                        │
│                           │                                   │
│                  ┌────────▼─────────┐                        │
│                  │  Detection       │                        │
│                  │  Rules Engine    │                        │
│                  └────────┬─────────┘                        │
│                           │                                   │
│            ┌──────────────┼──────────────┐                   │
│            │              │              │                    │
│     ┌──────▼──────┐ ┌────▼────┐  ┌─────▼──────┐            │
│     │Deduplicator │ │ Baseline│  │  Severity  │            │
│     │             │ │ Analyzer│  │  Classifier│            │
│     └──────┬──────┘ └────┬────┘  └─────┬──────┘            │
│            │              │              │                    │
│            └──────────────┴──────────────┘                   │
│                           │                                   │
│                  ┌────────▼─────────┐                        │
│                  │  Event Queue     │                        │
│                  │  (Persistent)    │                        │
│                  └────────┬─────────┘                        │
│                           │                                   │
│                  ┌────────▼─────────┐                        │
│                  │   mTLS Client    │                        │
│                  │   with Retry     │                        │
│                  └────────┬─────────┘                        │
└───────────────────────────┼─────────────────────────────────┘
                            │
                    ┌───────▼────────┐
                    │ Monitoring     │
                    │ Server API     │
                    └────────────────┘
```

## Implementation Guide

### Phase 1: Core Enhanced Agent (Already Complete)

The current `agent.py` provides:
- Basic log monitoring (auth.log, syslog, audit.log, etc.)
- Real-time tailing with `tail -F`
- Basic severity classification
- mTLS authentication
- Event queueing and transmission

### Phase 2: Enhanced Components (To Implement)

Given the scope of this enhancement, here's the modular implementation approach:

#### 1. Configuration Module (`config_loader.py`)

```python
import yaml
from dataclasses import dataclass
from typing import Dict, List, Any

@dataclass
class AgentConfig:
    """Configuration manager for enhanced agent"""

    def __init__(self, config_path: str = "config.yaml"):
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)

    def get(self, path: str, default=None):
        """Get config value by dot notation: 'detection.failed_auth.threshold'"""
        keys = path.split('.')
        value = self.config
        for key in keys:
            value = value.get(key, {})
            if value == {}:
                return default
        return value if value != {} else default
```

#### 2. Detection Rules Engine (`detection_engine.py`)

```python
from collections import defaultdict, deque
from datetime import datetime, timedelta
import hashlib
import re

class DetectionEngine:
    """
    Rule-based detection engine with:
    - Threshold-based detection (failed logins, etc.)
    - Pattern matching (dangerous commands)
    - Time-window correlation
    - State tracking
    """

    def __init__(self, config):
        self.config = config
        self.state = defaultdict(deque)  # Track events over time
        self.rules = self._load_rules()

    def analyze(self, event: Dict) -> Tuple[str, List[str]]:
        """
        Analyze event and return (severity, detection_reasons)
        Returns: ('high'|'medium'|'low', ['reason1', 'reason2'])
        """
        reasons = []
        severity = 'low'

        # Rule 1: Failed authentication threshold
        if event['event_type'] == 'authentication_failure':
            severity, reason = self._check_failed_auth_threshold(event)
            if reason:
                reasons.append(reason)

        # Rule 2: Dangerous command patterns
        if 'bash_history' in event.get('source_file', ''):
            severity_cmd, reason = self._check_dangerous_commands(event)
            if severity_cmd == 'high':
                severity = 'high'
                reasons.append(reason)

        # Rule 3: Privilege escalation
        if self._is_privilege_escalation(event):
            severity = 'high'
            reasons.append("Privilege escalation detected")

        # Rule 4: Rapid file operations (ransomware)
        if event['event_type'] in ['file_delete', 'file_modify']:
            severity_file, reason = self._check_rapid_file_ops(event)
            if severity_file == 'high':
                severity = 'high'
                reasons.append(reason)

        # Rule 5: Security tool tampering
        if self._is_security_tampering(event):
            severity = 'high'
            reasons.append("Security tool tampering detected")

        return severity, reasons

    def _check_failed_auth_threshold(self, event):
        """Check if failed auth attempts exceed threshold"""
        threshold = self.config.get('detection.failed_auth.threshold', 3)
        window = self.config.get('detection.failed_auth.window_seconds', 60)

        user = event.get('user', 'unknown')
        key = f"failed_auth_{user}"

        # Add to time-windowed queue
        now = datetime.now()
        self.state[key].append(now)

        # Remove old events outside window
        cutoff = now - timedelta(seconds=window)
        while self.state[key] and self.state[key][0] < cutoff:
            self.state[key].popleft()

        # Check threshold
        if len(self.state[key]) >= threshold:
            return 'high', f"Failed auth threshold exceeded: {len(self.state[key])} attempts in {window}s"

        return 'low', None
```

#### 3. File System Monitor (`fs_monitor.py`)

```python
import pyinotify
import threading
from pathlib import Path

class FileSystemMonitor:
    """inotify-based file system monitoring"""

    def __init__(self, config, event_callback):
        self.config = config
        self.callback = event_callback
        self.wm = pyinotify.WatchManager()
        self.notifier = None
        self.watch_descriptors = {}

    def start(self):
        """Start monitoring configured paths"""
        watch_paths = self.config.get('filesystem_monitoring.watch_paths', [])

        for watch in watch_paths:
            path = watch['path']
            recursive = watch.get('recursive', False)
            events = self._parse_events(watch.get('events', []))

            if recursive:
                wd = self.wm.add_watch(path, events, rec=True)
            else:
                wd = self.wm.add_watch(path, events)

            self.watch_descriptors[path] = wd

        # Create event handler
        handler = EventHandler(self.callback)
        self.notifier = pyinotify.Notifier(self.wm, handler)

        # Start in thread
        thread = threading.Thread(target=self.notifier.loop, daemon=True)
        thread.start()

    def _parse_events(self, event_list):
        """Convert event names to pyinotify masks"""
        mask = 0
        event_map = {
            'modify': pyinotify.IN_MODIFY,
            'create': pyinotify.IN_CREATE,
            'delete': pyinotify.IN_DELETE,
            'move': pyinotify.IN_MOVE,
        }
        for event in event_list:
            mask |= event_map.get(event, 0)
        return mask

class EventHandler(pyinotify.ProcessEvent):
    def __init__(self, callback):
        self.callback = callback

    def process_IN_MODIFY(self, event):
        self.callback({
            'event_type': 'file_modify',
            'path': event.pathname,
            'timestamp': datetime.now().isoformat()
        })
```

#### 4. Event Enrichment (`enrichment.py`)

```python
import hashlib
import socket
from pathlib import Path

class EventEnricher:
    """Enrich events with additional context"""

    def __init__(self, config):
        self.config = config
        self.dns_cache = {}

    def enrich(self, event: Dict) -> Dict:
        """Add enrichment fields to event"""

        # 1. Hash executables
        if self.config.get('enrichment.hash_executables') and 'exe' in event:
            event['sha256'] = self._hash_file(event['exe'])

        # 2. Reverse DNS
        if self.config.get('enrichment.reverse_dns') and 'dest_ip' in event:
            event['dest_hostname'] = self._reverse_dns(event['dest_ip'])

        # 3. Process tree
        if self.config.get('enrichment.process_tree') and 'pid' in event:
            event['process_tree'] = self._get_process_tree(event['pid'])

        # 4. Geolocation (if enabled)
        if self.config.get('enrichment.geoip.enabled') and 'dest_ip' in event:
            event['geo'] = self._geolocate(event['dest_ip'])

        return event

    def _hash_file(self, filepath: str) -> str:
        """Calculate SHA256 of file"""
        try:
            with open(filepath, 'rb') as f:
                return hashlib.sha256(f.read()).hexdigest()
        except:
            return None

    def _reverse_dns(self, ip: str) -> str:
        """Reverse DNS lookup with caching"""
        if ip in self.dns_cache:
            return self.dns_cache[ip]

        try:
            hostname = socket.gethostbyaddr(ip)[0]
            self.dns_cache[ip] = hostname
            return hostname
        except:
            return None
```

#### 5. Persistent Queue (`persistent_queue.py`)

```python
import sqlite3
import json
from queue import Queue
import threading

class PersistentQueue:
    """SQLite-backed persistent queue with retry logic"""

    def __init__(self, db_path: str, max_size_mb: int = 100):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.lock = threading.Lock()
        self._init_db()

    def _init_db(self):
        """Initialize queue table"""
        with self.lock:
            self.conn.execute('''
                CREATE TABLE IF NOT EXISTS event_queue (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event JSON NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    retry_count INTEGER DEFAULT 0,
                    last_error TEXT
                )
            ''')
            self.conn.commit()

    def enqueue(self, event: Dict):
        """Add event to persistent queue"""
        with self.lock:
            self.conn.execute(
                'INSERT INTO event_queue (event) VALUES (?)',
                (json.dumps(event),)
            )
            self.conn.commit()

    def dequeue_batch(self, batch_size: int = 50) -> List[Dict]:
        """Retrieve batch of events"""
        with self.lock:
            cursor = self.conn.execute(
                'SELECT id, event FROM event_queue ORDER BY id LIMIT ?',
                (batch_size,)
            )
            rows = cursor.fetchall()
            return [(row[0], json.loads(row[1])) for row in rows]

    def remove(self, event_ids: List[int]):
        """Remove successfully sent events"""
        with self.lock:
            placeholders = ','.join('?' * len(event_ids))
            self.conn.execute(
                f'DELETE FROM event_queue WHERE id IN ({placeholders})',
                event_ids
            )
            self.conn.commit()

    def mark_retry(self, event_id: int, error: str):
        """Mark event for retry"""
        with self.lock:
            self.conn.execute(
                'UPDATE event_queue SET retry_count = retry_count + 1, last_error = ? WHERE id = ?',
                (error, event_id)
            )
            self.conn.commit()
```

## Practical Implementation Strategy

Given the scope, here's the recommended approach:

### Option 1: Incremental Enhancement (Recommended)

Keep the current `agent.py` working and add features incrementally:

1. **Week 1: Configuration & Detection Engine**
   - Add `config.yaml` support
   - Implement `DetectionEngine` with threshold-based rules
   - Test with existing log sources

2. **Week 2: File System Monitoring**
   - Add `inotify` monitoring for critical files
   - Detect unauthorized file changes
   - Monitor cron/systemd modifications

3. **Week 3: Enhanced Parsers & Enrichment**
   - Improve log parsing for more event types
   - Add file hashing, reverse DNS
   - Implement process tree tracking

4. **Week 4: Persistent Queue & Alerting**
   - Add SQLite-backed queue
   - Implement retry logic with exponential backoff
   - Add immediate alerting for HIGH severity

5. **Week 5: Network & Process Monitoring**
   - Parse network connections from ss/netstat
   - Monitor auditd for process execution
   - Track privilege escalation

6. **Week 6: Baseline & Anomaly Detection**
   - Build behavioral baselines
   - Detect anomalies from normal patterns
   - Machine learning (optional)

### Option 2: Full Rewrite

Create `agent_v2.py` with complete architecture from scratch. This allows for:
- Clean, modular design
- Comprehensive testing
- Parallel development

But requires more upfront work.

## Quick Start (With Current Agent)

The current agent already provides strong detection. To enhance it immediately:

### 1. Add Detection Thresholds

```python
# Add to current agent.py
class StateTracker:
    def __init__(self):
        self.failed_logins = defaultdict(list)

    def check_threshold(self, user, timestamp):
        # Keep last 60 seconds of failures
        cutoff = timestamp - timedelta(seconds=60)
        self.failed_logins[user] = [
            t for t in self.failed_logins[user] if t > cutoff
        ]
        self.failed_logins[user].append(timestamp)

        # If >= 3 in 60s, return HIGH
        if len(self.failed_logins[user]) >= 3:
            return 'high'
        return 'medium'
```

### 2. Add File Hash Enrichment

```python
def enrich_with_hash(event):
    if 'exe' in event:
        try:
            with open(event['exe'], 'rb') as f:
                event['sha256'] = hashlib.sha256(f.read()).hexdigest()
        except:
            pass
    return event
```

### 3. Add Persistent Queue

```python
import sqlite3

class PersistQueue:
    def __init__(self):
        self.db = sqlite3.connect('queue.db')
        self.db.execute('CREATE TABLE IF NOT EXISTS queue (id INTEGER PRIMARY KEY, event TEXT)')

    def push(self, event):
        self.db.execute('INSERT INTO queue (event) VALUES (?)', (json.dumps(event),))
        self.db.commit()

    def pop_batch(self, n=50):
        rows = self.db.execute('SELECT id, event FROM queue LIMIT ?', (n,)).fetchall()
        return rows

    def delete(self, ids):
        self.db.execute(f'DELETE FROM queue WHERE id IN ({",".join("?" * len(ids))})', ids)
        self.db.commit()
```

## Testing

See `test_agent.py` for comprehensive tests including:
- Failed SSH detection
- Privilege escalation
- Ransomware simulation
- Network exfiltration

## Production Deployment

```bash
# Install dependencies
pip install pyyaml pyinotify psutil geoip2

# Configure
cp config.yaml.example config.yaml
vim config.yaml  # Adjust for your environment

# Test mode
python agent.py --test-mode --debug

# Production
sudo python agent.py  # Runs as service
```

## Performance Tuning

- Adjust `transmission.batch_size` for network efficiency
- Tune `detection.*` thresholds to balance FP/FN
- Enable/disable features via `features.*` flags
- Monitor memory with `performance.max_memory_mb`

## Security Considerations

- Agent runs as root to read protected logs
- mTLS ensures server authentication
- Config file should be 0600 permissions
- Audit agent's own activity

---

This architecture provides a robust foundation for production-grade host-based threat detection while maintaining the simplicity and reliability of the current agent.
