#!/usr/bin/env python3
"""
Device Registration Script for Insider Threat Monitoring System
This script generates unique client certificates for new devices.
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path
from datetime import datetime, timedelta

# Import the reusable device registration module
from device_registration import (
    generate_device_certificate,
    list_registered_devices,
    revoke_device_certificate,
    check_device_exists,
    DeviceRegistrationError
)

def run_command(cmd, cwd=None):
    """Run a shell command and return the result"""
    try:
        result = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"Error running command: {cmd}")
            print(f"Error: {result.stderr}")
            return False
        return True
    except Exception as e:
        print(f"Exception running command {cmd}: {e}")
        return False

def list_devices():
    """List all registered devices"""
    devices = list_registered_devices()

    if not devices:
        print("No devices registered yet.")
        return

    print(f"Registered Devices ({len(devices)}):")
    print("=" * 50)

    for device in devices:
        device_name = device['name']
        cert_path = device['cert_path']

        if not device['has_certificate']:
            print(f"Device: {device_name} (certificate missing)")
            print()
            continue

        try:
            result = subprocess.run(f"openssl x509 -in {cert_path} -noout -subject -dates",
                                  shell=True, capture_output=True, text=True)
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                subject = lines[0].replace('subject=', '')
                not_before = lines[1].replace('notBefore=', '')
                not_after = lines[2].replace('notAfter=', '')
                print(f"Device: {device_name}")
                print(f"  Subject: {subject}")
                print(f"  Valid From: {not_before}")
                print(f"  Valid Until: {not_after}")
                print()
        except Exception as e:
            print(f"Device: {device_name} (certificate details unavailable)")
            print()

def revoke_device(device_name):
    """Revoke a device certificate (placeholder for CRL implementation)"""
    result = revoke_device_certificate(device_name)

    if not result['success']:
        print(f"Error: {result['message']}")
        return False

    print(f"[WARNING] Certificate revocation for '{device_name}' is not fully implemented.")
    print(f"          This is a placeholder for Certificate Revocation List (CRL) implementation.")
    print(f"")
    print(f"Manual revocation steps:")
    print(f"1. {result['message']}")
    print(f"2. Update Nginx configuration to check CRL")
    print(f"3. Restart the Nginx service")
    print(f"")
    print(f"For production use, implement proper CRL or OCSP.")

    return True

def main():
    parser = argparse.ArgumentParser(description="Device Registration for Insider Threat Monitoring System")
    parser.add_argument("action", choices=["register", "list", "revoke"],
                      help="Action to perform")
    parser.add_argument("device_name", nargs="?",
                      help="Device name for register/revoke actions")
    parser.add_argument("--validity", type=int, default=365,
                      help="Certificate validity in days (default: 365)")

    args = parser.parse_args()

    if args.action == "register":
        if not args.device_name:
            print("Error: Device name is required for registration")
            sys.exit(1)

        try:
            # Use the module function with verbose output for CLI
            result = generate_device_certificate(args.device_name, args.validity, verbose=True)

            if result['success']:
                print(f"")
                print(f"Next Steps:")
                print(f"1. Copy the certificate files to the device")
                print(f"2. Update agent.py to use the new certificate paths")
                print(f"3. Test the connection with:")
                print(f"   curl -v https://localhost/api/logs --cert {result['cert_path']} --key {result['key_path']} --cacert certs/ca.crt")
                print(f"")
                print(f"Security Notes:")
                print(f"- Keep the private key secure")
                print(f"- Distribute the certificate to the device securely")
                print(f"- Consider implementing certificate revocation for compromised devices")
                sys.exit(0)
            else:
                sys.exit(1)

        except DeviceRegistrationError as e:
            print(f"[ERROR] Registration failed: {e}")
            sys.exit(1)
        except Exception as e:
            print(f"[ERROR] Unexpected error: {e}")
            sys.exit(1)

    elif args.action == "list":
        list_devices()
        sys.exit(0)

    elif args.action == "revoke":
        if not args.device_name:
            print("Error: Device name is required for revocation")
            sys.exit(1)

        if revoke_device(args.device_name):
            sys.exit(0)
        else:
            sys.exit(1)

if __name__ == "__main__":
    main()
