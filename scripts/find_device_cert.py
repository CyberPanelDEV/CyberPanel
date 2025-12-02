#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Helper script to find and display device certificate information
"""

import os
import sys
from datetime import datetime
from device_registration import list_registered_devices

# Set UTF-8 encoding for Windows console
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def main():
    print("=" * 70)
    print("DEVICE CERTIFICATE LOCATOR")
    print("=" * 70)
    print()

    # Check if certs directory exists
    if not os.path.exists("certs/clients"):
        print("❌ Error: certs/clients directory not found!")
        print("   Please ensure you're running this from the project root directory.")
        sys.exit(1)

    # Get all registered devices
    devices = list_registered_devices()

    if not devices:
        print("📭 No devices with certificates found.")
        print()
        print("To register a device:")
        print("  CLI: python register_device.py register <device-name>")
        print("  Web: Navigate to /admin/devices and click 'Add Device'")
        sys.exit(0)

    print(f"📱 Found {len(devices)} device(s) with certificates:\n")

    for i, device in enumerate(devices, 1):
        device_name = device['name']
        cert_path = device['cert_path']
        has_cert = device['has_certificate']

        print(f"{i}. Device: {device_name}")

        if not has_cert:
            print(f"   ❌ Status: Certificate files missing!")
            print(f"   Expected location: {cert_path}")
            print()
            continue

        # Get file information
        device_dir = os.path.dirname(cert_path)
        key_path = os.path.join(device_dir, "client.key")
        bundle_path = os.path.join(device_dir, "client.pem")

        # Get file modification times
        cert_mtime = os.path.getmtime(cert_path)
        cert_date = datetime.fromtimestamp(cert_mtime).strftime("%Y-%m-%d %H:%M:%S")

        print(f"   ✅ Status: Certificate found")
        print(f"   📅 Created: {cert_date}")
        print(f"   📁 Location: {device_dir}")
        print(f"   📄 Files:")
        print(f"      - Certificate: {cert_path}")
        print(f"      - Private Key: {key_path}")
        print(f"      - Bundle: {bundle_path}")

        # Check if all files exist
        missing = []
        if not os.path.exists(key_path):
            missing.append("client.key")
        if not os.path.exists(bundle_path):
            missing.append("client.pem")

        if missing:
            print(f"   ⚠️  Missing files: {', '.join(missing)}")

        print()

    print("=" * 70)
    print()
    print("💡 To view certificate details:")
    print("   openssl x509 -in certs/clients/<device-name>/client.crt -text -noout")
    print()
    print("💡 To verify certificate:")
    print("   openssl verify -CAfile certs/ca.crt certs/clients/<device-name>/client.crt")
    print()

if __name__ == "__main__":
    main()
