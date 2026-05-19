#!/bin/bash

LOG_PATH="/var/log/celery/crm"

echo "============================================="
echo "Stopping CRM Celery Worker"
echo "============================================="

# Kill by PID file
if [ -f "$LOG_PATH/celery_worker.pid" ]; then
    PID=$(cat $LOG_PATH/celery_worker.pid)
    echo "Found PID file with PID: $PID"
    
    # Try graceful shutdown first
    if ps -p $PID > /dev/null 2>&1; then
        echo "Stopping worker (PID: $PID)..."
        kill -TERM $PID 2>/dev/null
        sleep 3
        
        # Force kill if still running
        if ps -p $PID > /dev/null 2>&1; then
            echo "Force killing worker..."
            kill -KILL $PID 2>/dev/null
        fi
    fi
    
    # Remove PID file
    rm -f $LOG_PATH/celery_worker.pid
fi

# Kill any remaining celery processes
echo "Cleaning up any remaining Celery processes..."
pkill -f "celery.*worker" 2>/dev/null

sleep 2

# Verify stopped
if pgrep -f "celery.*worker" > /dev/null; then
    echo "⚠️  Some Celery processes still running"
    pgrep -f "celery.*worker"
else
    echo "✅ All Celery workers stopped successfully"
fi

echo "============================================="