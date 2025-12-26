#!/bin/bash
# Launch Linux Port Killer

LOG_FILE="$HOME/linux-port-killer.log"
echo "=== Port Killer Launch $(date) ===" >> "$LOG_FILE"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
echo "Script directory: $SCRIPT_DIR" >> "$LOG_FILE"
cd "$SCRIPT_DIR"

echo "Running python3 -m src.main..." >> "$LOG_FILE"
PYTHONPATH="$SCRIPT_DIR" python3 -m src.main >> "$LOG_FILE" 2>&1
EXIT_CODE=$?
echo "Exit code: $EXIT_CODE" >> "$LOG_FILE"
echo "" >> "$LOG_FILE"
