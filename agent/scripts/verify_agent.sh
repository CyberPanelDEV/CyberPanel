#!/bin/bash
################################################################################
# Verify Agent is Running in Continuous Real-Time Mode
################################################################################

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}============================================================${NC}"
echo -e "${BLUE}Verifying Agent Configuration${NC}"
echo -e "${BLUE}============================================================${NC}\n"

# 1. Check if agent.py has the correct main function
echo -e "${YELLOW}1. Checking agent.py for real-time monitoring...${NC}"

if grep -q "Real-time log monitoring and analysis for Kali Linux" agent.py; then
    echo -e "${GREEN}✓ Agent has enhanced real-time monitoring code${NC}"
else
    echo -e "${RED}✗ Agent does not have real-time monitoring code${NC}"
    echo -e "${YELLOW}  Please ensure agent.py has the updated main() function${NC}"
    exit 1
fi

if grep -q "start_log_monitoring()" agent.py; then
    echo -e "${GREEN}✓ Agent calls start_log_monitoring()${NC}"
else
    echo -e "${RED}✗ Agent missing start_log_monitoring() call${NC}"
    exit 1
fi

if grep -q "while True:" agent.py; then
    echo -e "${GREEN}✓ Agent has infinite monitoring loop${NC}"
else
    echo -e "${RED}✗ Agent missing continuous monitoring loop${NC}"
    exit 1
fi

echo ""

# 2. Check if agent is currently running
echo -e "${YELLOW}2. Checking if agent is running...${NC}"

if pgrep -f "python.*agent.py" > /dev/null; then
    AGENT_PID=$(pgrep -f "python.*agent.py")
    echo -e "${GREEN}✓ Agent is running (PID: $AGENT_PID)${NC}"

    # Check how long it's been running
    UPTIME=$(ps -p $AGENT_PID -o etime= 2>/dev/null | tr -d ' ')
    echo -e "${BLUE}  Uptime: $UPTIME${NC}"

    # Check number of threads
    THREADS=$(ps -Lp $AGENT_PID 2>/dev/null | wc -l)
    echo -e "${BLUE}  Threads: $((THREADS - 1))${NC}"

    if [ $THREADS -ge 6 ]; then
        echo -e "${GREEN}✓ Agent has monitoring threads (expected: 6, got: $((THREADS - 1)))${NC}"
    else
        echo -e "${YELLOW}⚠ Agent may not have all monitoring threads${NC}"
        echo -e "${YELLOW}  Expected: 6 (1 main + 5 log monitors)${NC}"
        echo -e "${YELLOW}  Got: $((THREADS - 1))${NC}"
    fi
else
    echo -e "${RED}✗ Agent is NOT running${NC}"
    echo -e "${YELLOW}  Start with: sudo python3 agent.py${NC}"
    exit 1
fi

echo ""

# 3. Check recent agent output
echo -e "${YELLOW}3. Checking agent output...${NC}"

if [ -f "agent.log" ]; then
    echo -e "${GREEN}✓ agent.log found${NC}"

    # Check for real-time monitoring messages
    if grep -q "Starting real-time log monitoring" agent.log; then
        echo -e "${GREEN}✓ Agent started in real-time mode${NC}"
    else
        echo -e "${YELLOW}⚠ No real-time monitoring start message found${NC}"
    fi

    if grep -q "Started.*monitoring threads" agent.log; then
        THREAD_COUNT=$(grep "Started.*monitoring threads" agent.log | tail -1 | grep -o '[0-9]' | head -1)
        echo -e "${GREEN}✓ Agent started $THREAD_COUNT monitoring threads${NC}"
    fi

    if grep -q "Agent is now monitoring system logs in real-time" agent.log; then
        echo -e "${GREEN}✓ Agent confirmed real-time monitoring active${NC}"
    fi

    # Check for recent activity
    echo ""
    echo -e "${BLUE}Last 5 log entries:${NC}"
    tail -5 agent.log | sed 's/^/  /'
else
    echo -e "${YELLOW}⚠ agent.log not found${NC}"
fi

echo ""

# 4. Test if agent is actively monitoring
echo -e "${YELLOW}4. Testing active monitoring...${NC}"

echo -e "${BLUE}Generating test event...${NC}"
logger -t test-verify "Agent verification test at $(date)"
echo "# Verification test command" >> ~/.bash_history

sleep 2

# Check if event was queued
if tail -10 agent.log 2>/dev/null | grep -q "Queued.*severity"; then
    echo -e "${GREEN}✓ Agent is actively monitoring and queuing events!${NC}"
    tail -3 agent.log | grep "Queued" | sed 's/^/  /'
else
    echo -e "${YELLOW}⚠ No queued events detected in last 10 lines${NC}"
    echo -e "${YELLOW}  This may be normal if log files are not very active${NC}"
fi

echo ""

# 5. Summary
echo -e "${BLUE}============================================================${NC}"
echo -e "${BLUE}Verification Summary${NC}"
echo -e "${BLUE}============================================================${NC}\n"

if pgrep -f "python.*agent.py" > /dev/null && grep -q "start_log_monitoring()" agent.py; then
    echo -e "${GREEN}✓✓✓ Agent is correctly configured and running in real-time mode${NC}\n"

    echo -e "${BLUE}What this means:${NC}"
    echo "  • Agent will run CONTINUOUSLY until you press Ctrl+C"
    echo "  • Agent monitors 5 log files in real-time using tail -F"
    echo "  • New log entries are automatically detected and sent"
    echo "  • Logs are sent to server every 5 seconds"
    echo ""

    echo -e "${BLUE}To test:${NC}"
    echo "  1. Run: sudo ./generate_test_events.sh"
    echo "  2. Watch agent.log: tail -f agent.log"
    echo "  3. Check dashboard: http://localhost:5173/logs"
    echo ""

    echo -e "${BLUE}To stop:${NC}"
    echo "  • Press Ctrl+C in the terminal running the agent"
    echo "  • Or run: sudo pkill -f agent.py"
    echo ""
else
    echo -e "${RED}✗✗✗ Agent is NOT properly configured or running${NC}\n"

    echo -e "${YELLOW}To fix:${NC}"
    echo "  1. Ensure agent.py has the latest code"
    echo "  2. Stop any running agents: sudo pkill -f agent.py"
    echo "  3. Start agent: sudo python3 agent.py"
    echo ""
fi

echo -e "${BLUE}============================================================${NC}\n"
