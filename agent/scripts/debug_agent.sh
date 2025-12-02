#!/bin/bash
# Debug script to run on Kali VM to diagnose agent_v2.py issues

echo "=== Agent v2 Debug Script ==="
echo ""

# Check 1: Is agent_v2.py in current directory?
echo "1. Checking for agent_v2.py..."
if [ -f "agent_v2.py" ]; then
    echo "   ✓ agent_v2.py found"
else
    echo "   ✗ agent_v2.py NOT FOUND in current directory"
    ls -la
    exit 1
fi

# Check 2: Is config.yaml in current directory?
echo ""
echo "2. Checking for config.yaml..."
if [ -f "config.yaml" ]; then
    echo "   ✓ config.yaml found"
else
    echo "   ✗ config.yaml NOT FOUND in current directory"
    echo "   This is likely the problem!"
    ls -la *.yaml 2>/dev/null || echo "   No YAML files found"
    exit 1
fi

# Check 3: Are certificates accessible?
echo ""
echo "3. Checking certificate paths from config.yaml..."
CA_CERT=$(grep "ca_cert:" config.yaml | awk '{print $2}' | tr -d '"')
CLIENT_CERT=$(grep "client_cert:" config.yaml | awk '{print $2}' | tr -d '"')
CLIENT_KEY=$(grep "client_key:" config.yaml | awk '{print $2}' | tr -d '"')

echo "   CA Cert: $CA_CERT"
if [ -f "$CA_CERT" ]; then
    echo "   ✓ CA certificate found"
else
    echo "   ✗ CA certificate NOT FOUND"
fi

echo "   Client Cert: $CLIENT_CERT"
if [ -f "$CLIENT_CERT" ]; then
    echo "   ✓ Client certificate found"
else
    echo "   ✗ Client certificate NOT FOUND"
fi

echo "   Client Key: $CLIENT_KEY"
if [ -f "$CLIENT_KEY" ]; then
    echo "   ✓ Client key found"
else
    echo "   ✗ Client key NOT FOUND"
fi

# Check 4: Python dependencies
echo ""
echo "4. Checking Python dependencies..."
python3 -c "import yaml; import requests; import pyinotify; print('✓ All required modules installed')" 2>&1

# Check 5: Try to run agent with verbose error output
echo ""
echo "5. Running agent with Python error tracing..."
echo "   Command: sudo python3 -u agent_v2.py --test-mode --debug 2>&1"
echo ""
sudo python3 -u agent_v2.py --test-mode --debug 2>&1

echo ""
echo "=== Debug complete ==="
