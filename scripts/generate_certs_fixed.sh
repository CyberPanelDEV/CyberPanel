#!/bin/bash

# mTLS Certificate Generation Script with Proper Extensions
# Fixes: Missing Authority Key Identifier issue

set -e

echo "🔐 Generating mTLS Certificates with Proper Extensions"
echo "======================================================="

# Create certs directory structure
echo "📁 Creating certificate directory structure..."
rm -rf certs/
mkdir -p certs/{clients,server}
mkdir -p certs/clients/example_device

# Create OpenSSL configuration for CA
cat > certs/ca.conf <<EOF
[ req ]
default_bits = 4096
prompt = no
default_md = sha256
distinguished_name = dn
x509_extensions = v3_ca

[ dn ]
C = US
ST = CA
L = San Francisco
O = InsiderThreat Corp
OU = Security
CN = InsiderThreat Root CA

[ v3_ca ]
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid:always,issuer:always
basicConstraints = critical, CA:TRUE
keyUsage = critical, keyCertSign, cRLSign
EOF

# Create OpenSSL configuration for Server
cat > certs/server.conf <<EOF
[ req ]
default_bits = 2048
prompt = no
default_md = sha256
distinguished_name = dn
req_extensions = v3_req

[ dn ]
C = US
ST = CA
L = San Francisco
O = InsiderThreat Corp
OU = Security
CN = insider-threat-server.local

[ v3_req ]
basicConstraints = CA:FALSE
keyUsage = critical, digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = @alt_names

[ v3_server ]
basicConstraints = CA:FALSE
keyUsage = critical, digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid,issuer
subjectAltName = @alt_names

[ alt_names ]
DNS.1 = insider-threat-server.local
DNS.2 = localhost
DNS.3 = *.insider-threat-server.local
IP.1 = 127.0.0.1
IP.2 = 192.168.1.8
IP.3 = 192.168.142.1
IP.4 = 192.168.27.1
IP.5 = 10.102.12.167
IP.6 = 192.168.41.1
IP.7 = 192.168.200.1
IP.8 = 172.20.10.2
EOF

# Create OpenSSL configuration for Client
cat > certs/client.conf <<EOF
[ req ]
default_bits = 2048
prompt = no
default_md = sha256
distinguished_name = dn
req_extensions = v3_req

[ dn ]
C = US
ST = CA
L = San Francisco
O = InsiderThreat Corp
OU = Security
CN = example-device-001

[ v3_req ]
basicConstraints = CA:FALSE
keyUsage = critical, digitalSignature, keyEncipherment
extendedKeyUsage = clientAuth

[ v3_client ]
basicConstraints = CA:FALSE
keyUsage = critical, digitalSignature, keyEncipherment
extendedKeyUsage = clientAuth
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid,issuer
EOF

# Generate Root CA with proper extensions
echo "🏛️  Generating Root Certificate Authority with extensions..."
openssl genrsa -out certs/ca.key 4096
openssl req -new -x509 -days 3650 -key certs/ca.key -out certs/ca.crt -config certs/ca.conf

# Generate Server Certificate with proper extensions
echo "🖥️  Generating Server Certificate with extensions..."
openssl genrsa -out certs/server/server.key 2048
openssl req -new -key certs/server/server.key -out certs/server/server.csr -config certs/server.conf
openssl x509 -req -days 365 -in certs/server/server.csr \
    -CA certs/ca.crt -CAkey certs/ca.key -CAcreateserial \
    -out certs/server/server.crt \
    -extfile certs/server.conf -extensions v3_server

# Generate Example Client Certificate with proper extensions
echo "📱 Generating Example Client Certificate with extensions..."
openssl genrsa -out certs/clients/example_device/client.key 2048
openssl req -new -key certs/clients/example_device/client.key -out certs/clients/example_device/client.csr -config certs/client.conf
openssl x509 -req -days 365 -in certs/clients/example_device/client.csr \
    -CA certs/ca.crt -CAkey certs/ca.key -CAcreateserial \
    -out certs/clients/example_device/client.crt \
    -extfile certs/client.conf -extensions v3_client

# Create certificate bundle for easier use
echo "📦 Creating certificate bundles..."
cat certs/clients/example_device/client.crt certs/clients/example_device/client.key > certs/clients/example_device/client.pem

# Set proper permissions
echo "🔒 Setting proper permissions..."
chmod 600 certs/ca.key certs/server/server.key certs/clients/example_device/client.key
chmod 644 certs/ca.crt certs/server/server.crt certs/clients/example_device/client.crt certs/clients/example_device/client.pem

# Clean up CSR and conf files
rm -f certs/server/server.csr certs/clients/example_device/client.csr
rm -f certs/ca.conf certs/server.conf certs/client.conf

echo ""
echo "✅ Certificate Generation Complete!"
echo "=================================="
echo ""

# Verify the certificates have proper extensions
echo "🔍 Verifying CA certificate extensions..."
openssl x509 -in certs/ca.crt -noout -text | grep -A2 "Authority Key Identifier"
if [ $? -eq 0 ]; then
    echo "✓ CA has Authority Key Identifier"
else
    echo "✗ WARNING: CA missing Authority Key Identifier"
fi

openssl x509 -in certs/ca.crt -noout -text | grep -A2 "Subject Key Identifier"
if [ $? -eq 0 ]; then
    echo "✓ CA has Subject Key Identifier"
else
    echo "✗ WARNING: CA missing Subject Key Identifier"
fi

echo ""
echo "📋 Certificate Summary:"
echo "----------------------"
echo "Root CA:"
echo "  - Private Key: certs/ca.key (4096-bit RSA)"
echo "  - Certificate: certs/ca.crt (Valid for 10 years)"
echo "  - Extensions: Authority Key Identifier, Subject Key Identifier, CA:TRUE"
echo ""
echo "Server Certificate:"
echo "  - Private Key: certs/server/server.key (2048-bit RSA)"
echo "  - Certificate: certs/server/server.crt (Valid for 1 year)"
echo "  - Subject: CN=insider-threat-server.local"
echo "  - SANs: localhost, 192.168.1.8, 192.168.142.1, 192.168.27.1"
echo "  - Extensions: Authority Key Identifier, Subject Key Identifier, serverAuth"
echo ""
echo "Example Client Certificate:"
echo "  - Private Key: certs/clients/example_device/client.key (2048-bit RSA)"
echo "  - Certificate: certs/clients/example_device/client.crt (Valid for 1 year)"
echo "  - Bundle: certs/clients/example_device/client.pem"
echo "  - Subject: CN=example-device-001"
echo "  - Extensions: Authority Key Identifier, Subject Key Identifier, clientAuth"
echo ""
echo "🔧 Next Steps:"
echo "1. Copy ca.crt to Kali VM: /home/kali/Desktop/kaliVMclientcert/ca.crt"
echo "2. Copy client.crt to Kali VM: /home/kali/Desktop/kaliVMclientcert/client.crt"
echo "3. Copy client.key to Kali VM: /home/kali/Desktop/kaliVMclientcert/client.key"
echo "4. Restart Docker: docker-compose down && docker-compose up -d"
echo "5. Test agent: sudo python3 /opt/insider-threat-agent/agent_v2.py --test-mode --debug"
echo ""
