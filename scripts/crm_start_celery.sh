#!/bin/bash

# Configuration
PROJECT_PATH="/home/klickitsolutions_in/public_html/crm.klickitsolutions.in/crm_klickit_co_in_live"
LOG_PATH="/var/log/celery/crm"
PYTHON_BIN="python3"
CELERY_APP="myproject"

# Create log directory if not exists
sudo mkdir -p $LOG_PATH
sudo chown -R www-data:www-data $LOG_PATH

# Stop any existing Celery instances
echo "Stopping existing Celery workers..."
pkill -f "celery.*worker"
sleep 2

# Change to project directory
cd $PROJECT_PATH

# Activate virtual environment if exists
if [ -d "env" ]; then
    source env/bin/activate
    echo "Virtual environment activated"
fi

# Start Celery Worker with solo pool
echo "Starting Celery Worker (solo pool)..."
nohup $PYTHON_BIN -m celery -A $CELERY_APP worker --loglevel=info --pool=solo --concurrency=4 --hostname=worker-solo@%h --pidfile=$LOG_PATH/celery_worker.pid > $LOG_PATH/celery_worker.log 2>&1 &
echo $! > $LOG_PATH/celery_worker.pid

echo ""
echo "✅ Celery Worker started successfully!"
echo "============================================="
echo "Celery Worker (Solo) - PID: $(cat $LOG_PATH/celery_worker.pid 2>/dev/null || echo 'N/A')"
echo "============================================="
echo "Log file: $LOG_PATH/celery_worker.log"
echo ""
echo "To check status: ./crm_status_celery.sh"
echo "To stop: ./crm_stop_celery.sh"
echo "To monitor logs: tail -f $LOG_PATH/celery_worker.log"