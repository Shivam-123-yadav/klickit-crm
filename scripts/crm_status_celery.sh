#!/bin/bash

LOG_PATH="/var/log/celery/crm"

echo "============================================="
echo "CRM Celery Worker Status"
echo "============================================="

if [ -f "$LOG_PATH/celery_worker.pid" ]; then
    PID=$(cat $LOG_PATH/celery_worker.pid)
    if ps -p $PID > /dev/null 2>&1; then
        echo "✅ Celery Worker is RUNNING"
        echo "   PID: $PID"
        echo "   Log file: $LOG_PATH/celery_worker.log"
        echo ""
        echo "Recent logs (last 5 lines):"
        echo "---------------------------------------------"
        tail -5 $LOG_PATH/celery_worker.log
    else
        echo "❌ Celery Worker is NOT RUNNING"
        echo "   PID file exists but process not found"
        echo "   You may need to run: ./crm_start_celery.sh"
    fi
else
    echo "❌ Celery Worker is NOT RUNNING"
    echo "   No PID file found"
    echo ""
    echo "To start Celery: ./crm_start_celery.sh"
fi

echo "============================================="