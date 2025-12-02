# Insider Threat & GRC Monitoring System with mTLS Authentication

A comprehensive security monitoring system that uses **Mutual TLS (mTLS)** authentication to ensure only authorized devices can send security logs and compliance data to the monitoring server.

## 🔐 What is mTLS?

**Mutual TLS (mTLS)** is a security protocol where both the client and server authenticate each other using digital certificates. Unlike regular TLS where only the server has a certificate, mTLS requires both parties to present valid certificates.

### How it works in this project:
1. **Server Certificate**: The Flask API server has a certificate (`server.crt`) signed by our Root CA
2. **Client Certificates**: Each device has a unique certificate (`client.crt`) signed by the same Root CA
3. **Certificate Authority (CA)**: Our Root CA (`ca.crt`) validates both server and client certificates
4. **Nginx Proxy**: Enforces mTLS authentication before forwarding requests to Flask

## 🏗️ Architecture

```
┌─────────────────┐    mTLS     ┌─────────────────┐    HTTP    ┌─────────────────┐
│   Device Agent  │ ──────────► │  Nginx Proxy    │ ────────► │  Flask API      │
│  (client.crt)   │             │  (server.crt)   │           │  (app.py)       │
└─────────────────┘             └─────────────────┘           └─────────────────┘
                                        │                              │
                                        │                              │
                                        ▼                              ▼
                                ┌─────────────────┐           ┌─────────────────┐
                                │   Root CA       │           │   MongoDB       │
                                │   (ca.crt)      │           │   Database      │
                                └─────────────────┘           └─────────────────┘
```

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose
- OpenSSL (for certificate generation)
- Python 3.8+ (for agent and scripts)

### 1. Generate Certificates

```bash
# Make the script executable (Linux/Mac)
chmod +x generate_certs.sh

# Run the certificate generation script
./generate_certs.sh
```

This creates:
- `certs/ca.key` & `certs/ca.crt` - Root Certificate Authority
- `certs/server/server.key` & `certs/server/server.crt` - Server certificate
- `certs/clients/example_device/client.key` & `certs/clients/example_device/client.crt` - Example client certificate

### 2. Start the System

```bash
# Start all services
docker-compose up --build
```

This starts:
- **MongoDB** on port 27017
- **Flask API** (internal, port 5000)
- **Nginx Proxy** on port 443 (HTTPS with mTLS)

### 3. Test the Connection

```bash
# Test with curl (using example certificate)
curl -v https://localhost/api/logs \
  --cert certs/clients/example_device/client.crt \
  --key certs/clients/example_device/client.key \
  --cacert certs/ca.crt \
  -H "Content-Type: application/json" \
  -d '{"username":"test","event_type":"test","details":"mTLS test"}'
```

### 4. Run the Python Agent

```bash
# Install dependencies
pip install requests psutil

# Run the agent
python agent.py
```

## 📱 Device Management

### Register a New Device

```bash
# Register a new device
python register_device.py register "laptop-001"

# List all registered devices
python register_device.py list

# Revoke a device certificate (placeholder)
python register_device.py revoke "laptop-001"
```

### Device Certificate Structure

```
certs/clients/
├── example_device/
│   ├── client.key      # Private key (keep secure!)
│   ├── client.crt      # Certificate
│   └── client.pem      # Bundle (cert + key)
└── laptop-001/
    ├── client.key
    ├── client.crt
    └── client.pem
```

## 🔧 Configuration

### Environment Variables

```bash
# Flask App
MONGO_URI=mongodb://root:rootpassword@mongo:27017/insider_threat_db?authSource=admin
FLASK_ENV=development
SECRET_KEY=your-secret-key-here
NGINX_CLIENT_VERIFY=on

# Agent Configuration (in agent.py)
SERVER_URL=https://localhost
CA_CERT_PATH=certs/ca.crt
CLIENT_CERT_PATH=certs/clients/example_device/client.crt
CLIENT_KEY_PATH=certs/clients/example_device/client.key
```

### Nginx Configuration

The `nginx.conf` file configures:
- **SSL/TLS**: Server certificate and modern cipher suites
- **Client Verification**: Requires valid client certificates
- **Security Headers**: HSTS, X-Frame-Options, etc.
- **Proxy Headers**: Forwards client certificate info to Flask

## 📊 API Endpoints

### Authentication Required (mTLS)
- `POST /api/logs` - Send security logs
- `POST /api/compliance` - Send compliance data
- `GET /api/logs` - Retrieve logs (with authentication)
- `GET /api/compliance` - Retrieve compliance data

### No Authentication Required
- `GET /health` - Health check endpoint

### Example API Usage

```bash
# Send a security log
curl -X POST https://localhost/api/logs \
  --cert client.crt --key client.key --cacert ca.crt \
  -H "Content-Type: application/json" \
  -d '{
    "username": "john.doe",
    "event_type": "file_access",
    "details": "Accessed sensitive document",
    "agent": "insider-threat-agent-v1.0"
  }'

# Send compliance data
curl -X POST https://localhost/api/compliance \
  --cert client.crt --key client.key --cacert ca.crt \
  -H "Content-Type: application/json" \
  -d '{
    "hostname": "workstation-001",
    "firewall": "enabled",
    "antivirus": "active",
    "encryption": "enabled",
    "patch_age_days": 5
  }'
```

## 🔍 Monitoring and Logging

### Flask Logs
The Flask application logs all mTLS authentication details:
```
2024-01-15 10:30:45 INFO mTLS Authentication - Client CN: laptop-001, Verify: SUCCESS, DN: CN=laptop-001,C=US,ST=CA,L=San Francisco,O=InsiderThreat Corp,OU=Security
2024-01-15 10:30:45 INFO Log inserted successfully - ID: 507f1f77bcf86cd799439011, Client: laptop-001, Event: file_access
```

### Nginx Logs
Nginx logs include client certificate information:
```
192.168.1.100 - - [15/Jan/2024:10:30:45 +0000] "POST /api/logs HTTP/2.0" 201 156 "https://localhost/" "insider-threat-agent/laptop-001" ssl_client_s_dn="CN=laptop-001,C=US,ST=CA,L=San Francisco,O=InsiderThreat Corp,OU=Security" ssl_client_verify="SUCCESS"
```

### Database Schema
Logs include mTLS context:
```json
{
  "_id": "507f1f77bcf86cd799439011",
  "username": "john.doe",
  "event_type": "file_access",
  "details": "Accessed sensitive document",
  "timestamp": "2024-01-15T10:30:45.123Z",
  "mtls_client_cn": "laptop-001",
  "mtls_client_dn": "CN=laptop-001,C=US,ST=CA,L=San Francisco,O=InsiderThreat Corp,OU=Security",
  "mtls_verify_status": "SUCCESS"
}
```

## 🛡️ Security Features

### Certificate Security
- **4096-bit RSA** Root CA private key
- **2048-bit RSA** server and client certificates
- **Modern TLS** protocols (TLS 1.2, TLS 1.3)
- **Strong cipher suites** only

### Access Control
- **Client Certificate Verification**: Only devices with valid certificates can connect
- **Certificate Authority Validation**: All certificates must be signed by our CA
- **Automatic Rejection**: Invalid certificates result in 403 Forbidden

### Audit Trail
- **Client Identification**: Every request logs the client certificate CN
- **Certificate Details**: Full DN and verification status logged
- **Request Tracking**: All API calls are logged with mTLS context

## 🔄 Certificate Lifecycle

### Certificate Generation
1. Root CA created once (10-year validity)
2. Server certificate created (1-year validity)
3. Client certificates created per device (1-year validity)

### Certificate Renewal
```bash
# Regenerate server certificate
openssl x509 -req -days 365 -in certs/server/server.csr -CA certs/ca.crt -CAkey certs/ca.key -CAcreateserial -out certs/server/server.crt

# Regenerate client certificate
python register_device.py register "device-name" --validity 365
```

### Certificate Revocation
Currently implemented as manual process:
1. Remove certificate files from `certs/clients/device-name/`
2. Update Nginx configuration to check CRL
3. Restart Nginx service

For production, implement:
- **Certificate Revocation List (CRL)**
- **Online Certificate Status Protocol (OCSP)**

## 🧪 Testing

### Test Valid Certificate
```bash
curl -v https://localhost/api/logs \
  --cert certs/clients/example_device/client.crt \
  --key certs/clients/example_device/client.key \
  --cacert certs/ca.crt \
  -H "Content-Type: application/json" \
  -d '{"username":"test","event_type":"test","details":"Valid certificate test"}'
```

### Test Invalid Certificate
```bash
# This should fail with 403 Forbidden
curl -v https://localhost/api/logs \
  --cert /path/to/invalid/cert.crt \
  --key /path/to/invalid/key.key \
  --cacert certs/ca.crt
```

### Test Without Certificate
```bash
# This should fail with 403 Forbidden
curl -v https://localhost/api/logs
```

## 🚨 Troubleshooting

### Common Issues

**1. Certificate Verification Failed**
```
Error: SSL: CERTIFICATE_VERIFY_FAILED
```
- Check that `ca.crt` is correct
- Verify certificate chain
- Ensure certificates are not expired

**2. Connection Refused**
```
Error: Connection refused
```
- Check if Docker containers are running: `docker-compose ps`
- Verify Nginx is listening on port 443
- Check firewall settings

**3. 403 Forbidden**
```
HTTP/2 403
```
- Client certificate not provided
- Invalid client certificate
- Certificate not signed by our CA

### Debug Commands

```bash
# Check certificate details
openssl x509 -in certs/clients/example_device/client.crt -text -noout

# Verify certificate against CA
openssl verify -CAfile certs/ca.crt certs/clients/example_device/client.crt

# Test SSL connection
openssl s_client -connect localhost:443 -cert certs/clients/example_device/client.crt -key certs/clients/example_device/client.key -CAfile certs/ca.crt

# Check Docker logs
docker-compose logs nginx_proxy
docker-compose logs flask_app
```

## 📚 Production Considerations

### Security Hardening
- Use hardware security modules (HSM) for CA private key
- Implement certificate pinning
- Regular security audits
- Monitor certificate expiration

### Scalability
- Load balancer with mTLS termination
- Certificate distribution automation
- Centralized certificate management
- Automated renewal processes

### Compliance
- Certificate Authority Browser (CAB) Forum guidelines
- SOC 2 Type II compliance
- GDPR data protection
- Industry-specific regulations

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 🙏 Acknowledgments

- [OpenSSL](https://www.openssl.org/) for certificate management
- [Nginx](https://nginx.org/) for reverse proxy and mTLS enforcement
- [Flask](https://flask.palletsprojects.com/) for the API framework
- [MongoDB](https://www.mongodb.com/) for data storage

---

**⚠️ Security Warning**: This is a demonstration system. For production use, implement proper certificate management, monitoring, and security controls according to your organization's security policies.