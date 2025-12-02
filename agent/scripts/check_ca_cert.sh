#!/bin/bash
# Check CA certificate for Authority Key Identifier
# Run this on Kali VM

echo "Checking CA certificate at /home/kali/Desktop/kaliVMclientcert/ca.crt..."
echo ""

if [ ! -f "/home/kali/Desktop/kaliVMclientcert/ca.crt" ]; then
    echo "ERROR: CA certificate not found!"
    exit 1
fi

echo "Certificate details:"
openssl x509 -in /home/kali/Desktop/kaliVMclientcert/ca.crt -noout -text | grep -A2 "Authority Key Identifier"

if [ $? -eq 0 ]; then
    echo ""
    echo "✓ Authority Key Identifier found"
else
    echo ""
    echo "✗ Authority Key Identifier MISSING - This is the problem!"
    echo ""
    echo "Solution: Regenerate CA certificate with proper extensions"
fi
