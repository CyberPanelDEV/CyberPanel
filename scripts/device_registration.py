#!/usr/bin/env python3
"""
Device Registration Module for Insider Threat Monitoring System
This module provides reusable functions for device certificate generation.
"""

import os
import sys
from pathlib import Path
from datetime import datetime, timedelta
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import Encoding, PrivateFormat, NoEncryption


class DeviceRegistrationError(Exception):
    """Custom exception for device registration errors"""
    pass


def safe_print(message):
    """Print message with fallback for systems that don't support Unicode/emojis"""
    try:
        print(message)
    except UnicodeEncodeError:
        # Remove emoji characters and try again
        import re
        clean_message = re.sub(r'[^\x00-\x7F]+', '', message)
        print(clean_message)


def validate_device_name(device_name):
    """
    Validate device name format

    Args:
        device_name (str): The device name to validate

    Returns:
        tuple: (is_valid, error_message)
    """
    if not device_name:
        return False, "Device name is required"

    if not device_name.replace('-', '').replace('_', '').isalnum():
        return False, "Device name must contain only alphanumeric characters, hyphens, and underscores"

    return True, None


def load_ca_certificate():
    """
    Load the CA certificate and private key

    Returns:
        tuple: (ca_private_key, ca_cert) or (None, None) on error

    Raises:
        DeviceRegistrationError: If CA certificate cannot be loaded
    """
    try:
        ca_key_path = "certs/ca.key"
        ca_cert_path = "certs/ca.crt"

        if not os.path.exists(ca_key_path):
            raise DeviceRegistrationError(f"CA key not found at {ca_key_path}")

        if not os.path.exists(ca_cert_path):
            raise DeviceRegistrationError(f"CA certificate not found at {ca_cert_path}")

        with open(ca_key_path, "rb") as f:
            ca_private_key = serialization.load_pem_private_key(f.read(), password=None)

        with open(ca_cert_path, "rb") as f:
            ca_cert = x509.load_pem_x509_certificate(f.read())

        return ca_private_key, ca_cert

    except DeviceRegistrationError:
        raise
    except Exception as e:
        raise DeviceRegistrationError(f"Error loading CA certificate: {e}")


def generate_device_certificate(device_name, validity_days=365, verbose=False):
    """
    Generate a client certificate for a new device

    Args:
        device_name (str): The unique name for the device
        validity_days (int): Number of days the certificate will be valid (default: 365)
        verbose (bool): If True, print detailed progress information (default: False)

    Returns:
        dict: Dictionary containing certificate paths and details
        {
            'success': True/False,
            'device_name': str,
            'device_dir': str,
            'key_path': str,
            'cert_path': str,
            'bundle_path': str,
            'serial_number': int,
            'valid_until': str (ISO format),
            'error': str (only if success=False)
        }

    Raises:
        DeviceRegistrationError: If certificate generation fails
    """
    result = {
        'success': False,
        'device_name': device_name
    }

    try:
        # Validate device name
        is_valid, error_msg = validate_device_name(device_name)
        if not is_valid:
            result['error'] = error_msg
            raise DeviceRegistrationError(error_msg)

        # Load CA certificate
        if verbose:
            safe_print(f"Loading CA certificate...")

        ca_private_key, ca_cert = load_ca_certificate()

        # Create device directory
        device_dir = f"certs/clients/{device_name}"
        os.makedirs(device_dir, exist_ok=True)

        if verbose:
            safe_print(f"[*] Generating certificate for device: {device_name}")
            safe_print(f"[*] Device directory: {device_dir}")

        # Generate private key
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )

        key_path = f"{device_dir}/client.key"
        with open(key_path, "wb") as f:
            f.write(private_key.private_bytes(
                encoding=Encoding.PEM,
                format=PrivateFormat.PKCS8,
                encryption_algorithm=NoEncryption()
            ))

        if verbose:
            safe_print(f"[+] Generated private key: {key_path}")

        # Create certificate signing request
        csr = x509.CertificateSigningRequestBuilder().subject_name(
            x509.Name([
                x509.NameAttribute(NameOID.COUNTRY_NAME, "US"),
                x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "CA"),
                x509.NameAttribute(NameOID.LOCALITY_NAME, "San Francisco"),
                x509.NameAttribute(NameOID.ORGANIZATION_NAME, "InsiderThreat Corp"),
                x509.NameAttribute(NameOID.ORGANIZATIONAL_UNIT_NAME, "Security"),
                x509.NameAttribute(NameOID.COMMON_NAME, device_name),
            ])
        ).sign(private_key, hashes.SHA256())

        # Create certificate
        cert = x509.CertificateBuilder().subject_name(
            csr.subject
        ).issuer_name(
            ca_cert.subject
        ).public_key(
            csr.public_key()
        ).serial_number(
            x509.random_serial_number()
        ).not_valid_before(
            datetime.utcnow()
        ).not_valid_after(
            datetime.utcnow() + timedelta(days=validity_days)
        ).sign(ca_private_key, hashes.SHA256())

        crt_path = f"{device_dir}/client.crt"
        with open(crt_path, "wb") as f:
            f.write(cert.public_bytes(Encoding.PEM))

        if verbose:
            safe_print(f"[+] Generated certificate: {crt_path}")

        # Create certificate bundle
        pem_path = f"{device_dir}/client.pem"
        with open(pem_path, "wb") as f:
            f.write(cert.public_bytes(Encoding.PEM))
            f.write(private_key.private_bytes(
                encoding=Encoding.PEM,
                format=PrivateFormat.PKCS8,
                encryption_algorithm=NoEncryption()
            ))

        if verbose:
            safe_print(f"[+] Generated certificate bundle: {pem_path}")

        # Set proper permissions
        os.chmod(key_path, 0o600)
        os.chmod(crt_path, 0o644)
        os.chmod(pem_path, 0o600)

        # Calculate expiration date
        valid_until = datetime.now() + timedelta(days=validity_days)

        # Populate result
        result.update({
            'success': True,
            'device_dir': device_dir,
            'key_path': key_path,
            'cert_path': crt_path,
            'bundle_path': pem_path,
            'serial_number': cert.serial_number,
            'valid_until': valid_until.isoformat()
        })

        if verbose:
            safe_print(f"[SUCCESS] Certificate generated successfully!")
            safe_print(f"")
            safe_print(f"Certificate Details:")
            safe_print(f"   Device Name: {device_name}")
            safe_print(f"   Subject: CN={device_name}")
            safe_print(f"   Serial Number: {cert.serial_number}")
            safe_print(f"   Valid Until: {valid_until.strftime('%Y-%m-%d')}")
            safe_print(f"")
            safe_print(f"Files Created:")
            safe_print(f"   Private Key: {key_path}")
            safe_print(f"   Certificate: {crt_path}")
            safe_print(f"   Bundle: {pem_path}")

        return result

    except DeviceRegistrationError as e:
        result['error'] = str(e)
        if verbose:
            safe_print(f"[ERROR] {e}")
        raise

    except Exception as e:
        error_msg = f"Unexpected error during certificate generation: {e}"
        result['error'] = error_msg
        if verbose:
            safe_print(f"[ERROR] {error_msg}")
        raise DeviceRegistrationError(error_msg)


def list_registered_devices():
    """
    List all registered devices with certificates

    Returns:
        list: List of device information dictionaries
        [
            {
                'name': str,
                'cert_path': str,
                'has_certificate': bool
            },
            ...
        ]
    """
    clients_dir = "certs/clients"

    if not os.path.exists(clients_dir):
        return []

    devices = []
    for item in os.listdir(clients_dir):
        device_path = os.path.join(clients_dir, item)
        if os.path.isdir(device_path):
            cert_path = os.path.join(device_path, "client.crt")
            devices.append({
                'name': item,
                'cert_path': cert_path,
                'has_certificate': os.path.exists(cert_path)
            })

    return sorted(devices, key=lambda x: x['name'])


def check_device_exists(device_name):
    """
    Check if a device certificate already exists

    Args:
        device_name (str): The device name to check

    Returns:
        bool: True if device certificate exists, False otherwise
    """
    device_dir = f"certs/clients/{device_name}"
    cert_path = f"{device_dir}/client.crt"

    return os.path.exists(device_dir) and os.path.exists(cert_path)


def revoke_device_certificate(device_name):
    """
    Placeholder for revoking a device certificate

    Note: This is a placeholder for Certificate Revocation List (CRL) implementation.
    For production use, implement proper CRL or OCSP.

    Args:
        device_name (str): The device name to revoke

    Returns:
        dict: Result dictionary
        {
            'success': bool,
            'message': str,
            'device_name': str
        }
    """
    device_dir = f"certs/clients/{device_name}"

    if not os.path.exists(device_dir):
        return {
            'success': False,
            'device_name': device_name,
            'message': f"Device '{device_name}' not found"
        }

    return {
        'success': True,
        'device_name': device_name,
        'message': 'Certificate revocation is not fully implemented. '
                   'This is a placeholder for Certificate Revocation List (CRL) implementation. '
                   f'To manually revoke, remove or rename the directory: {device_dir}'
    }


def delete_device_certificate(device_name):
    """
    Delete device certificate files and directory

    Args:
        device_name (str): The device name to delete

    Returns:
        dict: Result dictionary
        {
            'success': bool,
            'message': str,
            'device_name': str,
            'files_deleted': list (optional)
        }
    """
    import shutil

    device_dir = f"certs/clients/{device_name}"

    if not os.path.exists(device_dir):
        return {
            'success': False,
            'device_name': device_name,
            'message': f"Device certificate directory not found: {device_dir}"
        }

    try:
        # List files before deletion for logging
        files_deleted = []
        for root, dirs, files in os.walk(device_dir):
            for file in files:
                files_deleted.append(os.path.join(root, file))

        # Delete the entire directory
        shutil.rmtree(device_dir)

        return {
            'success': True,
            'device_name': device_name,
            'message': f"Successfully deleted certificate directory for device '{device_name}'",
            'files_deleted': files_deleted
        }
    except PermissionError as e:
        return {
            'success': False,
            'device_name': device_name,
            'message': f"Permission denied: Cannot delete {device_dir}. Error: {str(e)}"
        }
    except Exception as e:
        return {
            'success': False,
            'device_name': device_name,
            'message': f"Failed to delete certificate directory: {str(e)}"
        }
