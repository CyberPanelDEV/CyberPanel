#!/bin/bash

# mTLS Certificate Generation Script for Insider Threat Monitoring System
# This script creates a complete PKI infrastructure for mutual TLS authentication

set -e

echo "🔐 Generating mTLS Certificates for Insider Threat Monitoring System"
echo "=================================================================="

# Create certs directory structure
echo "📁 Creating certificate directory structure..."
rm -rf certs/
mkdir -p certs/{clients,server}
mkdir -p certs/clients/example_device

# Generate Root CA
echo "🏛️  Generating Root Certificate Authority..."
openssl genrsa -out certs/ca.key 4096
openssl req -new -x509 -days 3650 -key certs/ca.key -out certs/ca.crt -subj "/C=US/ST=CA/L=San Francisco/O=InsiderThreat Corp/OU=Security/CN=InsiderThreat Root CA"

# Generate Server Certificate
echo "🖥️  Generating Server Certificate..."
openssl genrsa -out certs/server/server.key 2048
openssl req -new -key certs/server/server.key -out certs/server/server.csr -subj "/C=US/ST=CA/L=San Francisco/O=InsiderThreat Corp/OU=Security/CN=insider-threat-server.local"
openssl x509 -req -days 365 -in certs/server/server.csr -CA certs/ca.crt -CAkey certs/ca.key -CAcreateserial -out certs/server/server.crt

# Generate Example Client Certificate
echo "📱 Generating Example Client Certificate..."
openssl genrsa -out certs/clients/example_device/client.key 2048
openssl req -new -key certs/clients/example_device/client.key -out certs/clients/example_device/client.csr -subj "/C=US/ST=CA/L=San Francisco/O=InsiderThreat Corp/OU=Security/CN=example-device-001"
openssl x509 -req -days 365 -in certs/clients/example_device/client.csr -CA certs/ca.crt -CAkey certs/ca.key -CAcreateserial -out certs/clients/example_device/client.crt

# Create certificate bundle for easier use
echo "📦 Creating certificate bundles..."
cat certs/clients/example_device/client.crt certs/clients/example_device/client.key > certs/clients/example_device/client.pem

# Set proper permissions
echo "🔒 Setting proper permissions..."
chmod 600 certs/ca.key certs/server/server.key certs/clients/example_device/client.key
chmod 644 certs/ca.crt certs/server/server.crt certs/clients/example_device/client.crt certs/clients/example_device/client.pem

# Clean up CSR files
rm -f certs/server/server.csr certs/clients/example_device/client.csr

echo ""
echo "✅ Certificate Generation Complete!"
echo "=================================="
echo ""
echo "📋 Certificate Summary:"
echo "----------------------"
echo "Root CA:"
echo "  - Private Key: certs/ca.key (4096-bit RSA)"
echo "  - Certificate: certs/ca.crt (Valid for 10 years)"
echo ""
echo "Server Certificate:"
echo "  - Private Key: certs/server/server.key (2048-bit RSA)"
echo "  - Certificate: certs/server/server.crt (Valid for 1 year)"
echo "  - Subject: CN=insider-threat-server.local"
echo ""
echo "Example Client Certificate:"
echo "  - Private Key: certs/clients/example_device/client.key (2048-bit RSA)"
echo "  - Certificate: certs/clients/example_device/client.crt (Valid for 1 year)"
echo "  - Bundle: certs/clients/example_device/client.pem"
echo "  - Subject: CN=example-device-001"
echo ""
echo "🔧 Next Steps:"
echo "1. Run: docker-compose up --build"
echo "2. Test with: curl -v https://localhost/api/logs --cert certs/clients/example_device/client.crt --key certs/clients/example_device/client.key --cacert certs/ca.crt"
echo "3. Register new devices with: python register_device.py <device-name>"
echo ""
echo "⚠️  Security Notes:"
echo "- Keep ca.key secure - it can sign any certificate"
echo "- Distribute ca.crt to all clients for server verification"
echo "- Store client certificates securely on each device"
echo "- Consider implementing certificate revocation lists (CRL) for production"
