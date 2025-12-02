#!/bin/bash
# setup_kali_logs.sh - Setup log files for Insider Threat Detection Agent on Kali Linux

set -e

echo "=========================================="
echo "Kali Linux Log File Setup"
echo "=========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo -e "${RED}Please run as root (use sudo)${NC}"
    exit 1
fi

# 1. Ensure auth.log exists and has correct permissions
echo -e "${YELLOW}[1/6] Setting up /var/log/auth.log...${NC}"
if [ ! -f /var/log/auth.log ]; then
    echo "Creating /var/log/auth.log..."
    touch /var/log/auth.log
    chmod 640 /var/log/auth.log
    chown root:adm /var/log/auth.log
    echo -e "${GREEN}✓ Created /var/log/auth.log${NC}"
else
    echo -e "${GREEN}✓ /var/log/auth.log already exists${NC}"
fi

# 2. Install and configure auditd
echo ""
echo -e "${YELLOW}[2/6] Setting up auditd (Linux Audit Daemon)...${NC}"
if ! command -v auditd &> /dev/null; then
    echo "Installing auditd..."
    apt-get update -qq
    apt-get install -y auditd audispd-plugins > /dev/null 2>&1
    systemctl enable auditd > /dev/null 2>&1
    systemctl start auditd > /dev/null 2>&1
    echo -e "${GREEN}✓ auditd installed and started${NC}"
else
    if systemctl is-active --quiet auditd; then
        echo -e "${GREEN}✓ auditd is already installed and running${NC}"
    else
        echo "Starting auditd..."
        systemctl enable auditd > /dev/null 2>&1
        systemctl start auditd > /dev/null 2>&1
        echo -e "${GREEN}✓ auditd started${NC}"
    fi
fi

# 3. Ensure rsyslog is running
echo ""
echo -e "${YELLOW}[3/6] Setting up rsyslog...${NC}"
if ! systemctl is-active --quiet rsyslog; then
    echo "Starting rsyslog..."
    systemctl enable rsyslog > /dev/null 2>&1
    systemctl start rsyslog > /dev/null 2>&1
    echo -e "${GREEN}✓ rsyslog started${NC}"
else
    echo -e "${GREEN}✓ rsyslog is already running${NC}"
fi

# 4. Install UFW (optional, for firewall logs)
echo ""
echo -e "${YELLOW}[4/6] Setting up UFW firewall logging...${NC}"
if ! command -v ufw &> /dev/null; then
    echo "Installing UFW..."
    apt-get install -y ufw > /dev/null 2>&1
    ufw logging on > /dev/null 2>&1
    echo -e "${GREEN}✓ UFW installed and logging enabled${NC}"
else
    ufw logging on > /dev/null 2>&1
    echo -e "${GREEN}✓ UFW logging enabled${NC}"
fi

# 5. Install fail2ban (optional, for intrusion prevention)
echo ""
echo -e "${YELLOW}[5/6] Setting up fail2ban...${NC}"
if ! command -v fail2ban-server &> /dev/null; then
    echo "Installing fail2ban..."
    apt-get install -y fail2ban > /dev/null 2>&1
    systemctl enable fail2ban > /dev/null 2>&1
    systemctl start fail2ban > /dev/null 2>&1
    echo -e "${GREEN}✓ fail2ban installed and started${NC}"
else
    if systemctl is-active --quiet fail2ban; then
        echo -e "${GREEN}✓ fail2ban is already installed and running${NC}"
    else
        systemctl enable fail2ban > /dev/null 2>&1
        systemctl start fail2ban > /dev/null 2>&1
        echo -e "${GREEN}✓ fail2ban started${NC}"
    fi
fi

# 6. Verify all log files
echo ""
echo -e "${YELLOW}[6/6] Verifying log files...${NC}"
echo ""

MISSING=0

if [ -f /var/log/auth.log ]; then
    echo -e "${GREEN}✓ /var/log/auth.log exists${NC}"
else
    echo -e "${RED}✗ /var/log/auth.log missing${NC}"
    MISSING=$((MISSING + 1))
fi

if [ -f /var/log/audit/audit.log ]; then
    echo -e "${GREEN}✓ /var/log/audit/audit.log exists${NC}"
else
    echo -e "${YELLOW}⚠ /var/log/audit/audit.log missing (optional)${NC}"
fi

if [ -f /var/log/syslog ]; then
    echo -e "${GREEN}✓ /var/log/syslog exists${NC}"
else
    echo -e "${RED}✗ /var/log/syslog missing${NC}"
    MISSING=$((MISSING + 1))
fi

if [ -f /var/log/kern.log ]; then
    echo -e "${GREEN}✓ /var/log/kern.log exists${NC}"
else
    echo -e "${YELLOW}⚠ /var/log/kern.log missing (optional)${NC}"
fi

if [ -f /var/log/ufw.log ]; then
    echo -e "${GREEN}✓ /var/log/ufw.log exists${NC}"
else
    echo -e "${YELLOW}⚠ /var/log/ufw.log missing (optional - will be created when UFW logs)${NC}"
fi

if [ -f /var/log/fail2ban.log ]; then
    echo -e "${GREEN}✓ /var/log/fail2ban.log exists${NC}"
else
    echo -e "${YELLOW}⚠ /var/log/fail2ban.log missing (optional - will be created when fail2ban logs)${NC}"
fi

echo ""
echo "=========================================="
if [ $MISSING -eq 0 ]; then
    echo -e "${GREEN}Setup complete! All required log files are available.${NC}"
    echo ""
    echo "You can now run the agent:"
    echo "  sudo python3 agent/agent_v2.py --test-mode --debug"
else
    echo -e "${YELLOW}Setup complete with $MISSING missing required file(s).${NC}"
    echo "The agent will continue with fallback enabled for optional files."
fi
echo "=========================================="

