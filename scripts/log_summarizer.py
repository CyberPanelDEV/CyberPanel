#!/usr/bin/env python3
"""
Log Summarizer Utility for Insider Threat Monitoring System

This module transforms various Linux system log entries into human-readable summaries
for frontend display. It handles multiple log sources including auth.log, audit.log,
syslog, kern.log, bash_history, and ufw.log.

The summarizer generates concise, non-technical summaries that include:
- Who performed the action (user)
- What action was performed (in plain English)
- When it occurred (formatted timestamp)
- On which device
- Risk level (severity)
"""

import re
from datetime import datetime, timezone
from typing import Dict, Optional, Tuple


class LogSummarizer:
    """
    Unified log summarizer that generates human-readable summaries for all log types
    """

    @staticmethod
    def summarize_log(log_entry: Dict) -> Dict:
        """
        Generate a human-readable summary for a log entry

        Args:
            log_entry: Dictionary containing log data with fields like:
                - event_type: Type of event
                - details: Event details
                - raw: Raw log data including parsed_data and log_type
                - username: User who triggered the event
                - severity: Risk level
                - timestamp: When the event occurred
                - device_name or mtls_client_cn: Device identifier

        Returns:
            Dictionary with added 'summary' field containing human-readable text
        """
        # Extract log type and parsed data
        raw = log_entry.get('raw', {})
        log_type = raw.get('log_type', 'unknown')
        parsed_data = raw.get('parsed_data', {})
        event_type = log_entry.get('event_type', 'unknown')
        details = log_entry.get('details', '')
        username = log_entry.get('username', 'unknown user')
        severity = log_entry.get('severity', 'low')

        # Get device name
        device_name = log_entry.get('device_name') or log_entry.get('mtls_client_cn') or raw.get('device_name', 'unknown device')

        # Get timestamp
        timestamp = log_entry.get('timestamp')
        if timestamp:
            if isinstance(timestamp, str):
                try:
                    timestamp = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                except:
                    timestamp = None
            if timestamp:
                time_str = timestamp.strftime('%b %d, %Y at %I:%M %p')
            else:
                time_str = 'recently'
        else:
            time_str = 'recently'

        # Generate summary based on log type
        summary = ""

        if log_type == 'auth':
            summary = LogSummarizer._summarize_auth_log(parsed_data, details, username, device_name, time_str, severity)
        elif log_type == 'audit':
            summary = LogSummarizer._summarize_audit_log(parsed_data, details, username, device_name, time_str, severity)
        elif log_type == 'syslog':
            summary = LogSummarizer._summarize_syslog(parsed_data, details, username, device_name, time_str, severity)
        elif log_type == 'kern':
            summary = LogSummarizer._summarize_kern_log(parsed_data, details, username, device_name, time_str, severity)
        elif log_type == 'bash_history':
            summary = LogSummarizer._summarize_bash_history(parsed_data, details, username, device_name, time_str, severity)
        elif log_type == 'ufw':
            summary = LogSummarizer._summarize_ufw_log(parsed_data, details, username, device_name, time_str, severity)
        else:
            # Generic summary for unknown log types
            summary = f"{username} performed {event_type} on {device_name} {time_str}"

        # Add summary to log entry
        result = log_entry.copy()
        result['summary'] = summary
        result['readable_time'] = time_str

        return result

    @staticmethod
    def _summarize_auth_log(parsed_data: Dict, details: str, username: str, device: str, time: str, severity: str) -> str:
        """Generate summary for auth.log entries"""
        message = parsed_data.get('message', details).lower()
        service = parsed_data.get('service', 'system')

        # SSH connection attempts
        if 'sshd' in service.lower() or 'ssh' in message:
            if 'accepted password' in message or 'accepted publickey' in message:
                return f"Successful SSH login by {username} on {device} {time}"
            elif 'failed password' in message or 'authentication failure' in message:
                return f"Failed SSH login attempt for {username} on {device} {time}"
            elif 'invalid user' in message:
                return f"SSH login attempt with invalid username on {device} {time}"
            elif 'connection closed' in message:
                return f"SSH connection closed for {username} on {device} {time}"
            elif 'session opened' in message:
                return f"SSH session started for {username} on {device} {time}"
            elif 'session closed' in message:
                return f"SSH session ended for {username} on {device} {time}"

        # Sudo commands
        if 'sudo' in message or 'sudo' in service.lower():
            if 'command' in message:
                return f"{username} executed privileged command via sudo on {device} {time}"
            elif 'incorrect password' in message:
                return f"Failed sudo attempt (wrong password) by {username} on {device} {time}"
            elif 'not in sudoers' in message:
                return f"Unauthorized sudo attempt by {username} on {device} {time}"
            elif 'session opened' in message:
                return f"{username} started elevated session via sudo on {device} {time}"

        # User switching (su)
        if service.lower() == 'su' or 'switch user' in message:
            if 'successful' in message or 'session opened' in message:
                return f"{username} switched to another user account on {device} {time}"
            elif 'failed' in message or 'authentication failure' in message:
                return f"Failed attempt to switch user by {username} on {device} {time}"

        # General login/logout
        if 'login' in message:
            if 'logged in' in message or 'session opened' in message:
                return f"{username} logged into {device} {time}"
            elif 'logout' in message or 'session closed' in message:
                return f"{username} logged out from {device} {time}"
            elif 'failed' in message:
                return f"Failed login attempt for {username} on {device} {time}"

        # Password changes
        if 'password' in message and 'changed' in message:
            return f"{username} changed their password on {device} {time}"

        # PAM (Pluggable Authentication Module) events
        if 'pam' in service.lower():
            if 'session opened' in message:
                return f"Authentication session started for {username} on {device} {time}"
            elif 'session closed' in message:
                return f"Authentication session ended for {username} on {device} {time}"

        # Default auth summary
        return f"Authentication event for {username} on {device} {time}"

    @staticmethod
    def _summarize_audit_log(parsed_data: Dict, details: str, username: str, device: str, time: str, severity: str) -> str:
        """Generate summary for audit.log entries"""
        audit_type = parsed_data.get('audit_type', 'UNKNOWN')
        message = parsed_data.get('message', details).lower()

        # User session events
        if audit_type == 'USER_START':
            return f"{username} started a new session on {device} {time}"
        elif audit_type == 'USER_END':
            return f"{username} ended their session on {device} {time}"
        elif audit_type == 'USER_LOGIN':
            return f"{username} logged in to {device} {time}"
        elif audit_type == 'USER_LOGOUT':
            return f"{username} logged out from {device} {time}"

        # Command execution
        elif audit_type == 'EXECVE':
            # Try to extract command from message
            cmd_match = re.search(r'a0="([^"]+)"', message)
            if cmd_match:
                command = cmd_match.group(1)
                return f"{username} executed command '{command}' on {device} {time}"
            return f"{username} executed a command on {device} {time}"

        # User commands (sudo, etc.)
        elif audit_type == 'USER_CMD':
            cmd_match = re.search(r'cmd=([^\s]+)', message)
            if cmd_match:
                command = cmd_match.group(1)
                return f"{username} ran privileged command '{command}' on {device} {time}"
            return f"{username} ran a privileged command on {device} {time}"

        # System calls
        elif audit_type == 'SYSCALL':
            # Extract syscall name if available
            syscall_match = re.search(r'syscall=(\w+)', message)
            if syscall_match:
                syscall = syscall_match.group(1)
                return f"System call '{syscall}' executed by {username} on {device} {time}"
            return f"System call executed by {username} on {device} {time}"

        # File access
        elif audit_type == 'PATH':
            path_match = re.search(r'name="([^"]+)"', message)
            if path_match:
                path = path_match.group(1)
                return f"{username} accessed file '{path}' on {device} {time}"
            return f"{username} accessed a file on {device} {time}"

        # Process title (command line)
        elif audit_type == 'PROCTITLE':
            return f"Process started by {username} on {device} {time}"

        # Authentication events
        elif audit_type in ['USER_AUTH', 'USER_ACCT']:
            if 'success' in message or 'granted' in message:
                return f"Authentication successful for {username} on {device} {time}"
            elif 'failed' in message or 'denied' in message:
                return f"Authentication failed for {username} on {device} {time}"
            return f"Authentication attempt by {username} on {device} {time}"

        # Service events
        elif audit_type in ['SERVICE_START', 'DAEMON_START']:
            return f"System service started on {device} {time}"
        elif audit_type in ['SERVICE_STOP', 'DAEMON_END']:
            return f"System service stopped on {device} {time}"

        # Default audit summary
        return f"Audit event ({audit_type}) for {username} on {device} {time}"

    @staticmethod
    def _summarize_syslog(parsed_data: Dict, details: str, username: str, device: str, time: str, severity: str) -> str:
        """Generate summary for syslog entries"""
        process = parsed_data.get('process', 'system')
        message = parsed_data.get('message', details).lower()

        # Systemd service management
        if 'systemd' in process.lower():
            if 'started' in message:
                service_match = re.search(r'started\s+(.+?)\.', message)
                if service_match:
                    service_name = service_match.group(1)
                    return f"Service '{service_name}' started on {device} {time}"
                return f"A service was started on {device} {time}"
            elif 'stopped' in message:
                service_match = re.search(r'stopped\s+(.+?)\.', message)
                if service_match:
                    service_name = service_match.group(1)
                    return f"Service '{service_name}' stopped on {device} {time}"
                return f"A service was stopped on {device} {time}"
            elif 'failed' in message:
                return f"Service failure detected on {device} {time}"
            elif 'reloaded' in message or 'reload' in message:
                return f"System configuration reloaded on {device} {time}"

        # Kernel messages
        if 'kernel' in process.lower():
            return f"Kernel event occurred on {device} {time}"

        # CRON jobs
        if 'cron' in process.lower():
            if 'cmd' in message:
                return f"Scheduled task executed on {device} {time}"
            return f"CRON event on {device} {time}"

        # Package management
        if any(pkg in process.lower() for pkg in ['apt', 'dpkg', 'yum', 'rpm']):
            if 'install' in message:
                return f"Software package installed on {device} {time}"
            elif 'remove' in message or 'uninstall' in message:
                return f"Software package removed from {device} {time}"
            elif 'update' in message or 'upgrade' in message:
                return f"Software packages updated on {device} {time}"
            return f"Package management activity on {device} {time}"

        # Network events
        if 'network' in message or 'dhcp' in process.lower():
            if 'up' in message or 'connected' in message:
                return f"Network interface connected on {device} {time}"
            elif 'down' in message or 'disconnected' in message:
                return f"Network interface disconnected on {device} {time}"
            return f"Network event on {device} {time}"

        # Default syslog summary
        return f"System event ({process}) on {device} {time}"

    @staticmethod
    def _summarize_kern_log(parsed_data: Dict, details: str, username: str, device: str, time: str, severity: str) -> str:
        """Generate summary for kern.log entries"""
        message = parsed_data.get('message', details).lower()

        # Critical kernel events
        if 'kernel panic' in message or 'panic' in message:
            return f"CRITICAL: Kernel panic occurred on {device} {time}"
        elif 'oops' in message:
            return f"CRITICAL: Kernel error (oops) on {device} {time}"
        elif 'out of memory' in message or 'oom' in message:
            return f"CRITICAL: System ran out of memory on {device} {time}"
        elif 'segfault' in message or 'segmentation fault' in message:
            return f"Application crash (segmentation fault) on {device} {time}"

        # Hardware events
        elif 'hardware error' in message or 'mce' in message:
            return f"Hardware error detected on {device} {time}"
        elif 'temperature' in message:
            return f"Temperature warning on {device} {time}"
        elif 'fan' in message:
            return f"Cooling system event on {device} {time}"

        # USB events
        elif 'usb' in message:
            if 'new' in message or 'connect' in message:
                return f"USB device connected to {device} {time}"
            elif 'disconnect' in message or 'removed' in message:
                return f"USB device disconnected from {device} {time}"
            return f"USB device event on {device} {time}"

        # Disk events
        elif 'disk' in message or 'ata' in message or 'scsi' in message:
            if 'error' in message or 'fail' in message:
                return f"Disk error detected on {device} {time}"
            return f"Disk activity on {device} {time}"

        # Module loading
        elif 'module' in message:
            if 'loaded' in message or 'insert' in message:
                return f"Kernel module loaded on {device} {time}"
            elif 'removed' in message or 'unload' in message:
                return f"Kernel module unloaded on {device} {time}"
            return f"Kernel module event on {device} {time}"

        # Network driver events
        elif any(net in message for net in ['eth', 'wlan', 'wifi', 'network']):
            if 'up' in message or 'link up' in message:
                return f"Network interface activated on {device} {time}"
            elif 'down' in message or 'link down' in message:
                return f"Network interface deactivated on {device} {time}"
            return f"Network driver event on {device} {time}"

        # Default kernel summary
        return f"Kernel event on {device} {time}"

    @staticmethod
    def _summarize_bash_history(parsed_data: Dict, details: str, username: str, device: str, time: str, severity: str) -> str:
        """Generate summary for bash_history entries"""
        command = parsed_data.get('command', details)

        # Truncate very long commands
        if len(command) > 80:
            command_display = command[:77] + "..."
        else:
            command_display = command

        # Categorize commands for better summaries
        cmd_lower = command.lower()

        # File operations
        if cmd_lower.startswith(('rm ', 'rm -', 'del ')):
            return f"{username} deleted files on {device} {time} using: {command_display}"
        elif cmd_lower.startswith(('cp ', 'copy ')):
            return f"{username} copied files on {device} {time}"
        elif cmd_lower.startswith(('mv ', 'move ')):
            return f"{username} moved files on {device} {time}"
        elif cmd_lower.startswith(('mkdir ', 'md ')):
            return f"{username} created directory on {device} {time}"

        # System administration
        elif cmd_lower.startswith('sudo '):
            return f"{username} executed privileged command on {device} {time}: {command_display}"
        elif cmd_lower.startswith(('systemctl ', 'service ')):
            return f"{username} managed system services on {device} {time}"
        elif cmd_lower.startswith(('apt', 'yum', 'dnf', 'rpm', 'dpkg')):
            return f"{username} performed package management on {device} {time}"

        # Network commands
        elif cmd_lower.startswith(('ssh ', 'scp ', 'sftp ', 'rsync ')):
            return f"{username} initiated remote connection from {device} {time}"
        elif cmd_lower.startswith(('wget ', 'curl ', 'download ')):
            return f"{username} downloaded content on {device} {time}"
        elif cmd_lower.startswith(('ping ', 'traceroute ', 'nslookup ', 'dig ')):
            return f"{username} ran network diagnostic on {device} {time}"

        # File viewing/editing
        elif cmd_lower.startswith(('cat ', 'less ', 'more ', 'head ', 'tail ')):
            return f"{username} viewed file content on {device} {time}"
        elif cmd_lower.startswith(('vim ', 'vi ', 'nano ', 'emacs ', 'gedit ')):
            return f"{username} edited files on {device} {time}"

        # Security-sensitive commands
        elif cmd_lower.startswith(('chmod ', 'chown ', 'chgrp ')):
            return f"{username} changed file permissions on {device} {time}"
        elif 'password' in cmd_lower or 'passwd' in cmd_lower:
            return f"{username} performed password-related operation on {device} {time}"

        # Generic command execution
        return f"{username} executed command on {device} {time}: {command_display}"

    @staticmethod
    def _summarize_ufw_log(parsed_data: Dict, details: str, username: str, device: str, time: str, severity: str) -> str:
        """Generate summary for ufw.log (firewall) entries"""
        action = parsed_data.get('action', 'UNKNOWN')
        fw_details = parsed_data.get('details', details)

        # Extract source IP if available
        src_match = re.search(r'SRC=([\d.]+)', fw_details)
        dst_match = re.search(r'DST=([\d.]+)', fw_details)
        proto_match = re.search(r'PROTO=(\w+)', fw_details)
        dpt_match = re.search(r'DPT=(\d+)', fw_details)

        src_ip = src_match.group(1) if src_match else "unknown IP"
        dst_ip = dst_match.group(1) if dst_match else "unknown destination"
        protocol = proto_match.group(1) if proto_match else "unknown protocol"
        port = dpt_match.group(1) if dpt_match else "unknown port"

        # Generate summary based on action
        if action.upper() == 'BLOCK':
            if dpt_match:
                return f"Firewall blocked {protocol} connection from {src_ip} to port {port} on {device} {time}"
            return f"Firewall blocked connection from {src_ip} on {device} {time}"
        elif action.upper() == 'ALLOW':
            if dpt_match:
                return f"Firewall allowed {protocol} connection from {src_ip} to port {port} on {device} {time}"
            return f"Firewall allowed connection from {src_ip} on {device} {time}"
        elif action.upper() == 'DENY':
            return f"Firewall denied connection from {src_ip} on {device} {time}"
        elif action.upper() == 'REJECT':
            return f"Firewall rejected connection from {src_ip} on {device} {time}"

        # Default firewall summary
        return f"Firewall event ({action}) from {src_ip} on {device} {time}"


def add_summary_to_logs(logs: list) -> list:
    """
    Add human-readable summaries to a list of log entries

    Args:
        logs: List of log entry dictionaries

    Returns:
        List of log entries with added 'summary' fields
    """
    return [LogSummarizer.summarize_log(log) for log in logs]


def add_summary_to_log(log: dict) -> dict:
    """
    Add human-readable summary to a single log entry

    Args:
        log: Log entry dictionary

    Returns:
        Log entry with added 'summary' field
    """
    return LogSummarizer.summarize_log(log)
