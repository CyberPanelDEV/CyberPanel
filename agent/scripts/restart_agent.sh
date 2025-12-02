#!/bin/bash
################################################################################
# Restart Agent in Real-Time Monitoring Mode
################################################################################

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}============================================================${NC}"
echo -e "${BLUE}Restarting Insider Threat Agent${NC}"
echo -e "${BLUE}============================================================${NC}\n"

# 1. Stop any running agents
echo -e "${YELLOW}1. Stopping any running agents...${NC}"

if pgrep -f "python.*agent.py" > /dev/null; then
    OLD_PID=$(pgrep -f "python.*agent.py")
    echo -e "${BLUE}Found running agent (PID: $OLD_PID)${NC}"

    sudo pkill -f "python.*agent.py"
    sleep 2

    if pgrep -f "python.*agent.py" > /dev/null; then
        echo -e "${YELLOW}Agent still running, forcing stop...${NC}"
        sudo pkill -9 -f "python.*agent.py"
        sleep 1
    fi

    echo -e "${GREEN}✓ Old agent stopped${NC}"
else
    echo -e "${BLUE}No running agent found${NC}"
fi

echo ""

# 2. Clear old log file
echo -e "${YELLOW}2. Archiving old logs...${NC}"

if [ -f "agent.log" ]; then
    TIMESTAMP=$(date +%Y%m%d_%H%M%S)
    mv agent.log "agent.log.${TIMESTAMP}"
    echo -e "${GREEN}✓ Old log archived to agent.log.${TIMESTAMP}${NC}"
else
    echo -e "${BLUE}No old log file found${NC}"
fi

echo ""

# 3. Verify agent.py has real-time monitoring
echo -e "${YELLOW}3. Verifying agent configuration...${NC}"

if ! grep -q "start_log_monitoring()" agent.py; then
    echo -e "${RED}✗ ERROR: agent.py does not have real-time monitoring code!${NC}"
    echo -e "${YELLOW}Please ensure you have the updated agent.py file${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Agent has real-time monitoring code${NC}"

echo ""

# 4. Start agent
echo -e "${YELLOW}4. Starting agent...${NC}\n"

echo -e "${BLUE}Choose startup mode:${NC}"
echo "  1) Foreground (interactive - you'll see output, press Ctrl+C to stop)"
echo "  2) Background (runs in background, logs to agent.log)"
echo ""
echo -n "Enter choice [1-2]: "
read -r choice

echo ""

case $choice in
    1)
        echo -e "${GREEN}Starting agent in foreground mode...${NC}"
        echo -e "${YELLOW}Press Ctrl+C to stop the agent${NC}"
        echo ""
        sleep 2
        sudo python3 agent.py
        ;;
    2)
        echo -e "${GREEN}Starting agent in background mode...${NC}"

        sudo nohup python3 agent.py > agent_output.log 2>&1 &
        AGENT_PID=$!

        echo -e "${GREEN}✓ Agent started in background (PID: $AGENT_PID)${NC}"

        sleep 3

        # Verify it's running
        if pgrep -f "python.*agent.py" > /dev/null; then
            echo -e "${GREEN}✓ Agent is running${NC}"
            echo ""
            echo -e "${BLUE}To monitor output:${NC}"
            echo "  tail -f agent.log"
            echo ""
            echo -e "${BLUE}To stop agent:${NC}"
            echo "  sudo pkill -f agent.py"
            echo ""
            echo -e "${BLUE}To check status:${NC}"
            echo "  ./verify_agent.sh"
            echo ""

            echo -e "${YELLOW}Showing initial startup (5 seconds)...${NC}\n"
            sleep 2
            tail -20 agent.log 2>/dev/null || cat agent_output.log 2>/dev/null

        else
            echo -e "${RED}✗ Agent failed to start!${NC}"
            echo -e "${YELLOW}Check agent_output.log for errors:${NC}"
            cat agent_output.log 2>/dev/null || cat agent.log 2>/dev/null
            exit 1
        fi
        ;;
    *)
        echo -e "${RED}Invalid choice${NC}"
        exit 1
        ;;
esac

echo ""
echo -e "${BLUE}============================================================${NC}"
echo -e "${GREEN}Agent restart complete!${NC}"
echo -e "${BLUE}============================================================${NC}\n"
