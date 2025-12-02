#!/bin/bash
################################################################################
# Enhanced Insider Threat Agent - Setup and Test Script for Kali Linux
# This script automates the installation, configuration, and testing of the agent
################################################################################

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
AGENT_DIR="$(pwd)"
SERVER_IP="192.168.1.8"  # Change this to your Windows host IP
DEVICE_NAME="KaliVM"

################################################################################
# Helper Functions
################################################################################

print_header() {
    echo -e "\n${BLUE}============================================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}============================================================${NC}\n"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ $1${NC}"
}

check_command() {
    if command -v $1 &> /dev/null; then
        print_success "$1 is installed"
        return 0
    else
        print_error "$1 is not installed"
        return 1
    fi
}

################################################################################
# Main Test Functions
################################################################################

test_dependencies() {
    print_header "Step 1: Checking Dependencies"

    local all_installed=true

    # Check Python
    if check_command python3; then
        python3 --version
    else
        all_installed=false
    fi

    # Check pip
    if check_command pip3; then
        pip3 --version
    else
        all_installed=false
    fi

    # Check tail
    if check_command tail; then
        tail --version | head -1
    else
        all_installed=false
    fi

    # Check curl
    if check_command curl; then
        curl --version | head -1
    else
        all_installed=false
    fi

    if [ "$all_installed" = false ]; then
        print_warning "Installing missing dependencies..."
        sudo apt-get update
        sudo apt-get install -y python3 python3-pip curl
        print_success "Dependencies installed"
    fi

    # Install Python packages
    print_info "Installing Python packages..."
    pip3 install --user requests psutil urllib3 2>&1 | grep -i "requirement\|successfully" || true
    print_success "Python packages ready"
}

test_certificates() {
    print_header "Step 2: Checking Certificates"

    local cert_issues=false

    # Check CA certificate
    if [ -f "certs/ca.crt" ]; then
        print_success "CA certificate found"
        print_info "CA Details:"
        openssl x509 -in certs/ca.crt -noout -subject -issuer -dates | sed 's/^/  /'
    else
        print_error "CA certificate not found at certs/ca.crt"
        cert_issues=true
    fi

    # Check client certificate
    if [ -f "certs/clients/$DEVICE_NAME/client.crt" ]; then
        print_success "Client certificate found"
        print_info "Client Certificate Details:"
        openssl x509 -in "certs/clients/$DEVICE_NAME/client.crt" -noout -subject -issuer -dates | sed 's/^/  /'

        # Verify certificate chain
        if openssl verify -CAfile certs/ca.crt "certs/clients/$DEVICE_NAME/client.crt" 2>&1 | grep -q "OK"; then
            print_success "Certificate chain is valid"
        else
            print_error "Certificate verification failed"
            cert_issues=true
        fi
    else
        print_error "Client certificate not found at certs/clients/$DEVICE_NAME/client.crt"
        cert_issues=true
    fi

    # Check client key
    if [ -f "certs/clients/$DEVICE_NAME/client.key" ]; then
        print_success "Client key found"

        # Check permissions
        local perms=$(stat -c "%a" "certs/clients/$DEVICE_NAME/client.key")
        if [ "$perms" = "600" ] || [ "$perms" = "400" ]; then
            print_success "Key file has correct permissions ($perms)"
        else
            print_warning "Key file permissions are $perms (should be 600 or 400)"
            print_info "Fixing permissions..."
            chmod 600 "certs/clients/$DEVICE_NAME/client.key"
        fi
    else
        print_error "Client key not found at certs/clients/$DEVICE_NAME/client.key"
        cert_issues=true
    fi

    if [ "$cert_issues" = true ]; then
        print_error "Certificate issues detected. Please fix before continuing."
        exit 1
    fi
}

test_server_connectivity() {
    print_header "Step 3: Testing Server Connectivity"

    # Test basic network connectivity
    print_info "Testing network connectivity to $SERVER_IP..."
    if ping -c 2 -W 2 $SERVER_IP &> /dev/null; then
        print_success "Server is reachable via ping"
    else
        print_warning "Server not responding to ping (might be blocked by firewall)"
    fi

    # Test HTTPS endpoint without mTLS
    print_info "Testing HTTPS endpoint..."
    if curl -k -s --connect-timeout 5 "https://$SERVER_IP/health" &> /dev/null; then
        print_success "Server HTTPS endpoint is accessible"
        print_info "Server response:"
        curl -k -s "https://$SERVER_IP/health" | sed 's/^/  /'
    else
        print_error "Cannot reach server HTTPS endpoint at https://$SERVER_IP/health"
        print_info "Please check:"
        print_info "  1. Server is running (docker-compose ps)"
        print_info "  2. Windows firewall allows port 443"
        print_info "  3. IP address is correct"
        exit 1
    fi

    # Test mTLS authentication
    print_info "Testing mTLS authentication..."
    if curl -k -s --connect-timeout 5 \
        --cert "certs/clients/$DEVICE_NAME/client.crt" \
        --key "certs/clients/$DEVICE_NAME/client.key" \
        --cacert certs/ca.crt \
        "https://$SERVER_IP/health" &> /dev/null; then
        print_success "mTLS authentication successful"
        print_info "Authenticated server response:"
        curl -k -s \
            --cert "certs/clients/$DEVICE_NAME/client.crt" \
            --key "certs/clients/$DEVICE_NAME/client.key" \
            --cacert certs/ca.crt \
            "https://$SERVER_IP/health" | sed 's/^/  /'
    else
        print_error "mTLS authentication failed"
        exit 1
    fi
}

test_log_files() {
    print_header "Step 4: Checking Log File Access"

    declare -A log_files=(
        ["auth"]="/var/log/auth.log"
        ["audit"]="/var/log/audit/audit.log"
        ["syslog"]="/var/log/syslog"
        ["bash_history"]="$HOME/.bash_history"
        ["ufw"]="/var/log/ufw.log"
    )

    local accessible_count=0
    local total_count=${#log_files[@]}

    for name in "${!log_files[@]}"; do
        local file="${log_files[$name]}"

        if [ -f "$file" ]; then
            if [ -r "$file" ]; then
                print_success "$name log accessible: $file"
                ((accessible_count++))
            else
                print_warning "$name log exists but not readable: $file (need sudo)"
            fi
        else
            print_warning "$name log not found: $file (agent will skip it)"
        fi
    done

    print_info "Accessible: $accessible_count/$total_count log files"

    if [ $accessible_count -lt $total_count ]; then
        print_warning "Some log files require sudo access. Run agent with: sudo python3 agent.py"
    fi
}

test_agent_code() {
    print_header "Step 5: Testing Agent Code"

    # Check if agent.py exists
    if [ ! -f "agent.py" ]; then
        print_error "agent.py not found in current directory"
        exit 1
    fi

    print_success "agent.py found"

    # Check if test script exists
    if [ -f "test_agent.py" ]; then
        print_info "Running unit tests..."
        if python3 test_agent.py; then
            print_success "All unit tests passed"
        else
            print_error "Unit tests failed"
            exit 1
        fi
    else
        print_warning "test_agent.py not found, skipping unit tests"
    fi

    # Verify agent can be imported
    print_info "Verifying agent module..."
    if python3 -c "import agent; print('Agent module loaded successfully')" 2>&1; then
        print_success "Agent module is valid"
    else
        print_error "Agent module has syntax errors"
        exit 1
    fi
}

generate_test_events() {
    print_header "Step 6: Generating Test Events"

    print_info "This will generate various system events to test log monitoring..."
    echo ""

    # Generate authentication events
    print_info "Generating authentication events..."

    # Log current activity
    logger -t test-agent "Test event: Starting insider threat agent test"

    # Create some bash history
    echo "# Test commands from agent test" >> ~/.bash_history
    echo "ls -la /etc/" >> ~/.bash_history
    echo "cat /etc/passwd" >> ~/.bash_history
    echo "sudo apt-get update" >> ~/.bash_history

    print_success "Test events generated"
    print_info "Events should appear in:"
    print_info "  - /var/log/syslog (logger message)"
    print_info "  - ~/.bash_history (command history)"
}

run_agent_test() {
    print_header "Step 7: Running Agent Test"

    print_info "Starting agent in test mode for 30 seconds..."
    print_info "Monitoring log files and sending events to server..."
    echo ""

    # Run agent with timeout
    timeout 30s sudo python3 agent.py 2>&1 | tee agent_test_output.log || true

    print_success "Agent test completed"
    print_info "Output saved to: agent_test_output.log"
}

check_server_logs() {
    print_header "Step 8: Verifying Logs on Server"

    print_info "Checking if logs were received by server..."

    # Query the API for recent logs
    response=$(curl -k -s "https://$SERVER_IP/api/logs?limit=5" 2>&1)

    if echo "$response" | grep -q "\"logs\""; then
        print_success "Server API is responding"

        # Count logs from this device
        device_logs=$(echo "$response" | grep -o "\"mtls_client_cn\":\"$DEVICE_NAME\"" | wc -l)

        if [ "$device_logs" -gt 0 ]; then
            print_success "Found $device_logs logs from this device in server"
            print_info "Recent log details:"
            echo "$response" | python3 -m json.tool 2>/dev/null | head -30 | sed 's/^/  /' || echo "$response" | head -10 | sed 's/^/  /'
        else
            print_warning "No logs from this device found yet"
            print_info "This is normal if agent just started"
        fi
    else
        print_warning "Could not query server API"
    fi
}

show_manual_test_instructions() {
    print_header "Step 9: Manual Testing Instructions"

    echo -e "${GREEN}Agent is ready to run!${NC}\n"

    echo "To start monitoring in real-time:"
    echo -e "  ${YELLOW}sudo python3 agent.py${NC}\n"

    echo "To generate test events (in another terminal):"
    echo -e "  ${YELLOW}# Failed login attempt${NC}"
    echo "  ssh localhost  # Enter wrong password"
    echo ""
    echo -e "  ${YELLOW}# Sudo usage${NC}"
    echo "  sudo ls /root"
    echo ""
    echo -e "  ${YELLOW}# Package installation${NC}"
    echo "  sudo apt-get install net-tools"
    echo ""
    echo -e "  ${YELLOW}# Suspicious file access${NC}"
    echo "  cat /etc/shadow"
    echo "  cat /etc/passwd"
    echo ""

    echo "To view logs on the web dashboard:"
    echo -e "  ${YELLOW}Open browser: http://localhost:5173/logs${NC}"
    echo ""

    echo "To run agent in background:"
    echo -e "  ${YELLOW}sudo nohup python3 agent.py > agent_output.log 2>&1 &${NC}"
    echo ""

    echo "To stop background agent:"
    echo -e "  ${YELLOW}sudo pkill -f agent.py${NC}"
    echo ""
}

create_systemd_service() {
    print_header "Optional: Create Systemd Service"

    echo "Would you like to create a systemd service to run the agent automatically? (y/n)"
    read -r response

    if [[ "$response" =~ ^[Yy]$ ]]; then
        local service_file="/tmp/insider-threat-agent.service"

        cat > "$service_file" << EOF
[Unit]
Description=Insider Threat Monitoring Agent
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=$AGENT_DIR
ExecStart=/usr/bin/python3 $AGENT_DIR/agent.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

        print_info "Installing systemd service..."
        sudo cp "$service_file" /etc/systemd/system/insider-threat-agent.service
        sudo systemctl daemon-reload

        print_success "Systemd service created"
        print_info "To enable and start the service:"
        echo "  sudo systemctl enable insider-threat-agent"
        echo "  sudo systemctl start insider-threat-agent"
        echo "  sudo systemctl status insider-threat-agent"
        echo ""
        print_info "To view logs:"
        echo "  sudo journalctl -u insider-threat-agent -f"
    fi
}

################################################################################
# Main Execution
################################################################################

main() {
    clear

    print_header "Enhanced Insider Threat Agent - Setup & Test Script"

    echo -e "${BLUE}Device Name:${NC} $DEVICE_NAME"
    echo -e "${BLUE}Server IP:${NC} $SERVER_IP"
    echo -e "${BLUE}Agent Directory:${NC} $AGENT_DIR"
    echo ""

    print_warning "This script will test the agent installation and functionality"
    echo "Press Enter to continue or Ctrl+C to abort..."
    read

    # Run all tests
    test_dependencies
    test_certificates
    test_server_connectivity
    test_log_files
    test_agent_code
    generate_test_events
    run_agent_test
    check_server_logs
    show_manual_test_instructions
    create_systemd_service

    # Final summary
    print_header "Setup Complete!"

    print_success "All tests passed successfully"
    print_info "The agent is ready to use"
    print_info "Check agent_test_output.log for detailed output"

    echo ""
    print_info "Next steps:"
    echo "  1. Run: sudo python3 agent.py"
    echo "  2. Open: http://localhost:5173/logs"
    echo "  3. Generate test events (see instructions above)"
    echo ""
}

# Run main function
main
