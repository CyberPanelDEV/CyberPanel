#!/bin/bash
# Install Agent v2 dependencies on Kali Linux
# Kali uses externally-managed Python, so we must use apt instead of pip

echo "Installing Agent v2 dependencies on Kali Linux..."
echo ""

# Update package list
echo "1. Updating package list..."
sudo apt update

# Install Python3 and required packages
echo ""
echo "2. Installing Python3 packages..."
sudo apt install -y \
    python3 \
    python3-yaml \
    python3-requests \
    python3-pyinotify \
    python3-urllib3

# Verify installations
echo ""
echo "3. Verifying installations..."

python3 -c "import yaml; print('✓ PyYAML installed')" 2>/dev/null || echo "✗ PyYAML FAILED"
python3 -c "import requests; print('✓ requests installed')" 2>/dev/null || echo "✗ requests FAILED"
python3 -c "import pyinotify; print('✓ pyinotify installed')" 2>/dev/null || echo "✗ pyinotify FAILED"
python3 -c "import urllib3; print('✓ urllib3 installed')" 2>/dev/null || echo "✗ urllib3 FAILED"

echo ""
echo "4. Testing agent_v2.py import..."
cd /opt/insider-threat-agent
python3 -c "import agent_v2; print('✓ agent_v2.py imports successfully')" 2>&1

echo ""
echo "="*60
echo "Installation complete!"
echo "="*60
echo ""
echo "Now test the agent:"
echo "  cd /opt/insider-threat-agent"
echo "  sudo python3 test_agent_minimal.py"
echo "  sudo python3 agent_v2.py --test-mode --debug"
