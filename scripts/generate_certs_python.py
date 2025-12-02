#!/usr/bin/env python3
"""
Certificate Generation Script using Python cryptography library
This script creates mTLS certificates without requiring OpenSSL command line tools
"""

import os
import ipaddress
from datetime import datetime, timedelta
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import Encoding, PrivateFormat, NoEncryption

def create_certificate_directory():
    """Create the certificate directory structure"""
    directories = [
        "certs",
        "certs/server",
        "certs/clients",
        "certs/clients/example_device"
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"📁 Created directory: {directory}")

def generate_private_key(key_size=2048, filename=None):
    """Generate a private key"""
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=key_size,
    )
    
    if filename:
        with open(filename, "wb") as f:
            f.write(private_key.private_bytes(
                encoding=Encoding.PEM,
                format=PrivateFormat.PKCS8,
                encryption_algorithm=NoEncryption()
            ))
        print(f"🔑 Generated private key: {filename}")
    
    return private_key

def create_certificate_signing_request(private_key, subject_name, filename=None):
    """Create a certificate signing request"""
    csr = x509.CertificateSigningRequestBuilder().subject_name(
        x509.Name([
            x509.NameAttribute(NameOID.COUNTRY_NAME, "US"),
            x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "CA"),
            x509.NameAttribute(NameOID.LOCALITY_NAME, "San Francisco"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "InsiderThreat Corp"),
            x509.NameAttribute(NameOID.ORGANIZATIONAL_UNIT_NAME, "Security"),
            x509.NameAttribute(NameOID.COMMON_NAME, subject_name),
        ])
    ).sign(private_key, hashes.SHA256())
    
    if filename:
        with open(filename, "wb") as f:
            f.write(csr.public_bytes(Encoding.PEM))
        print(f"📝 Generated CSR: {filename}")
    
    return csr

def create_certificate(csr, ca_private_key, ca_cert, validity_days=365, filename=None):
    """Create a certificate from a CSR"""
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
    ).add_extension(
        x509.SubjectAlternativeName([
            x509.DNSName("localhost"),
            x509.DNSName("insider-threat-server.local"),
            x509.IPAddress(ipaddress.IPv4Address("192.168.1.8")),
        ]),
        critical=False,
    ).sign(ca_private_key, hashes.SHA256())
    
    if filename:
        with open(filename, "wb") as f:
            f.write(cert.public_bytes(Encoding.PEM))
        print(f"📜 Generated certificate: {filename}")
    
    return cert

def create_ca_certificate():
    """Create the Root Certificate Authority"""
    print("🏛️  Generating Root Certificate Authority...")
    
    # Generate CA private key (4096-bit)
    ca_private_key = generate_private_key(4096, "certs/ca.key")
    
    # Create CA certificate
    ca_cert = x509.CertificateBuilder().subject_name(
        x509.Name([
            x509.NameAttribute(NameOID.COUNTRY_NAME, "US"),
            x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "CA"),
            x509.NameAttribute(NameOID.LOCALITY_NAME, "San Francisco"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "InsiderThreat Corp"),
            x509.NameAttribute(NameOID.ORGANIZATIONAL_UNIT_NAME, "Security"),
            x509.NameAttribute(NameOID.COMMON_NAME, "InsiderThreat Root CA"),
        ])
    ).issuer_name(
        x509.Name([
            x509.NameAttribute(NameOID.COUNTRY_NAME, "US"),
            x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "CA"),
            x509.NameAttribute(NameOID.LOCALITY_NAME, "San Francisco"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "InsiderThreat Corp"),
            x509.NameAttribute(NameOID.ORGANIZATIONAL_UNIT_NAME, "Security"),
            x509.NameAttribute(NameOID.COMMON_NAME, "InsiderThreat Root CA"),
        ])
    ).public_key(
        ca_private_key.public_key()
    ).serial_number(
        x509.random_serial_number()
    ).not_valid_before(
        datetime.utcnow()
    ).not_valid_after(
        datetime.utcnow() + timedelta(days=3650)  # 10 years
    ).add_extension(
        x509.BasicConstraints(ca=True, path_length=None),
        critical=True,
    ).sign(ca_private_key, hashes.SHA256())
    
    # Save CA certificate
    with open("certs/ca.crt", "wb") as f:
        f.write(ca_cert.public_bytes(Encoding.PEM))
    print("📜 Generated CA certificate: certs/ca.crt")
    
    return ca_private_key, ca_cert

def create_server_certificate(ca_private_key, ca_cert):
    """Create the server certificate"""
    print("🖥️  Generating Server Certificate...")
    
    # Generate server private key
    server_private_key = generate_private_key(2048, "certs/server/server.key")
    
    # Create server CSR
    server_csr = create_certificate_signing_request(
        server_private_key, 
        "insider-threat-server.local"
    )
    
    # Create server certificate
    server_cert = create_certificate(
        server_csr, 
        ca_private_key, 
        ca_cert, 
        365, 
        "certs/server/server.crt"
    )
    
    return server_private_key, server_cert

def create_client_certificate(ca_private_key, ca_cert):
    """Create the example client certificate"""
    print("📱 Generating Example Client Certificate...")
    
    # Generate client private key
    client_private_key = generate_private_key(2048, "certs/clients/example_device/client.key")
    
    # Create client CSR
    client_csr = create_certificate_signing_request(
        client_private_key, 
        "example-device-001"
    )
    
    # Create client certificate
    client_cert = create_certificate(
        client_csr, 
        ca_private_key, 
        ca_cert, 
        365, 
        "certs/clients/example_device/client.crt"
    )
    
    # Create certificate bundle
    with open("certs/clients/example_device/client.pem", "wb") as f:
        f.write(client_cert.public_bytes(Encoding.PEM))
        f.write(client_private_key.private_bytes(
            encoding=Encoding.PEM,
            format=PrivateFormat.PKCS8,
            encryption_algorithm=NoEncryption()
        ))
    print("📦 Generated certificate bundle: certs/clients/example_device/client.pem")
    
    return client_private_key, client_cert

def main():
    """Main function to generate all certificates"""
    print("🔐 Generating mTLS Certificates for Insider Threat Monitoring System")
    print("==================================================================")
    
    # Create directory structure
    create_certificate_directory()
    
    # Generate CA
    ca_private_key, ca_cert = create_ca_certificate()
    
    # Generate server certificate
    server_private_key, server_cert = create_server_certificate(ca_private_key, ca_cert)
    
    # Generate client certificate
    client_private_key, client_cert = create_client_certificate(ca_private_key, ca_cert)
    
    print("")
    print("✅ Certificate Generation Complete!")
    print("==================================")
    print("")
    print("📋 Certificate Summary:")
    print("----------------------")
    print("Root CA:")
    print("  - Private Key: certs/ca.key (4096-bit RSA)")
    print("  - Certificate: certs/ca.crt (Valid for 10 years)")
    print("")
    print("Server Certificate:")
    print("  - Private Key: certs/server/server.key (2048-bit RSA)")
    print("  - Certificate: certs/server/server.crt (Valid for 1 year)")
    print("  - Subject: CN=insider-threat-server.local")
    print("")
    print("Example Client Certificate:")
    print("  - Private Key: certs/clients/example_device/client.key (2048-bit RSA)")
    print("  - Certificate: certs/clients/example_device/client.crt (Valid for 1 year)")
    print("  - Bundle: certs/clients/example_device/client.pem")
    print("  - Subject: CN=example-device-001")
    print("")
    print("🔧 Next Steps:")
    print("1. Run: docker-compose up --build")
    print("2. Test with: curl -v https://localhost/api/logs --cert certs/clients/example_device/client.crt --key certs/clients/example_device/client.key --cacert certs/ca.crt")
    print("3. Register new devices with: python register_device.py <device-name>")
    print("")
    print("⚠️  Security Notes:")
    print("- Keep ca.key secure - it can sign any certificate")
    print("- Distribute ca.crt to all clients for server verification")
    print("- Store client certificates securely on each device")
    print("- Consider implementing certificate revocation lists (CRL) for production")

if __name__ == "__main__":
    main()
