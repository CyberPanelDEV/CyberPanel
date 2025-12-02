# Fix SSL Certificate Verification Error

## Problem
Agent v2 on Kali VM shows this error:
```
SSLError(SSLCertVerificationError(1, '[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Missing Authority Key Identifier (_ssl.c:1033)'))
```

## Root Cause
The CA certificate was generated without the `Authority Key Identifier` extension, which is required for proper SSL/TLS validation.

## Solution

### Step 1: Regenerate Certificates (✓ DONE on Windows)
The certificates have been regenerated with proper extensions including:
- Subject Key Identifier
- Authority Key Identifier
- Proper key usage extensions

Location on Windows:
- CA: `C:\Users\mohan\Desktop\insider-threat-server\certs\ca.crt`
- Client Cert: `C:\Users\mohan\Desktop\insider-threat-server\certs\clients\example_device\client.crt`
- Client Key: `C:\Users\mohan\Desktop\insider-threat-server\certs\clients\example_device\client.key`

### Step 2: Copy Certificates to Kali VM

**Option A: Using Simple HTTP Download (EASIEST)**

1. On Windows, run the certificate server:
   ```bash
   python serve_certs.py
   ```

2. On Kali VM, download the certificates:
   ```bash
   mkdir -p /home/kali/Desktop/kaliVMclientcert
   cd /home/kali/Desktop/kaliVMclientcert

   curl -O http://192.168.1.8:8000/ca.crt
   curl -o client.crt http://192.168.1.8:8000/clients/example_device/client.crt
   curl -o client.key http://192.168.1.8:8000/clients/example_device/client.key

   chmod 600 client.key
   chmod 644 ca.crt client.crt
   ```

**Option B: Using SCP (if SSH is enabled on Windows)**

```bash
# On Kali VM
mkdir -p /home/kali/Desktop/kaliVMclientcert
cd /home/kali/Desktop/kaliVMclientcert

scp mohan@192.168.1.8:"C:/Users/mohan/Desktop/insider-threat-server/certs/ca.crt" ./ca.crt
scp mohan@192.168.1.8:"C:/Users/mohan/Desktop/insider-threat-server/certs/clients/example_device/client.crt" ./client.crt
scp mohan@192.168.1.8:"C:/Users/mohan/Desktop/insider-threat-server/certs/clients/example_device/client.key" ./client.key

chmod 600 client.key
chmod 644 ca.crt client.crt
```

**Option C: Manual Copy**

1. Open Windows Explorer: `C:\Users\mohan\Desktop\insider-threat-server\certs\`
2. Copy the three files to a USB drive or shared folder
3. Transfer to Kali VM at `/home/kali/Desktop/kaliVMclientcert/`

### Step 3: Verify Certificates on Kali VM

Run this command to verify the CA has the proper extensions:

```bash
openssl x509 -in /home/kali/Desktop/kaliVMclientcert/ca.crt -noout -text | grep -A3 "Authority Key Identifier"
```

You should see:
```
X509v3 Authority Key Identifier:
    keyid:5B:0D:AF:06:75:E1:F8:6B:58:11:D0:3D:DD:E5:E2:C0:36:89:56:EC
```

### Step 4: Verify config.yaml on Kali VM

Make sure your [agent_v2.py](c:\Users\mohan\Desktop\insider-threat-server\agent_v2.py) config points to the correct certificate paths:

```yaml
server:
  url: "https://192.168.1.8"
  mtls:
    ca_cert: "/home/kali/Desktop/kaliVMclientcert/ca.crt"
    client_cert: "/home/kali/Desktop/kaliVMclientcert/client.crt"
    client_key: "/home/kali/Desktop/kaliVMclientcert/client.key"
```

### Step 5: Test Agent Connection

```bash
cd /opt/insider-threat-agent
sudo python3 agent_v2.py --test-mode --debug
```

You should see:
- ✓ No SSL certificate verification errors
- ✓ Connection successful
- ✓ Events being sent and received

### Step 6: Run Agent in Production Mode

Once testing succeeds:

```bash
sudo python3 /opt/insider-threat-agent/agent_v2.py
```

## Troubleshooting

### Still getting SSL errors?

1. **Verify certificate files exist:**
   ```bash
   ls -l /home/kali/Desktop/kaliVMclientcert/
   ```

2. **Check certificate validity:**
   ```bash
   openssl x509 -in /home/kali/Desktop/kaliVMclientcert/ca.crt -noout -dates
   openssl x509 -in /home/kali/Desktop/kaliVMclientcert/client.crt -noout -dates
   ```

3. **Verify CA certificate has extensions:**
   ```bash
   openssl x509 -in /home/kali/Desktop/kaliVMclientcert/ca.crt -noout -text | grep "X509v3"
   ```

4. **Test server connectivity:**
   ```bash
   curl -k https://192.168.1.8:443/health
   ```
   Should return: `{"api":"ok","mongo":"ok"}`

5. **Test with new certificates:**
   ```bash
   curl --cacert /home/kali/Desktop/kaliVMclientcert/ca.crt \
        --cert /home/kali/Desktop/kaliVMclientcert/client.crt \
        --key /home/kali/Desktop/kaliVMclientcert/client.key \
        https://192.168.1.8:443/health
   ```

### Connection refused?

Make sure Windows Firewall allows port 443:
```powershell
# On Windows
powershell -Command "Get-NetFirewallRule -DisplayName 'Insider Threat Server*'"
```

## Summary

✓ Server is running on Windows at 192.168.1.8:443
✓ New certificates generated with proper extensions
✓ Docker containers restarted with new certificates
✓ Firewall configured to allow port 443

**Next Step:** Copy the certificates to Kali VM and test!
