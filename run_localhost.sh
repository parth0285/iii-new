#!/bin/bash

# Port configurations
BACKEND_PORT=8000
FRONTEND_PORT=5173

# Find correct python interpreter
PYTHON_BIN="/Library/Frameworks/Python.framework/Versions/3.12/bin/python3"
if [ ! -f "$PYTHON_BIN" ]; then
    PYTHON_BIN="python3"
fi

echo "================================================================="
echo "  OFFLINE RESUME PARSER & FACULTY EVALUATION SYSTEM BOOTSTRAPPER  "
echo "================================================================="

# Trap ctrl+c and kill backend and frontend processes
cleanup() {
    echo -e "\nShutting down backend and frontend servers..."
    kill $BACKEND_PID 2>/dev/null
    kill $FRONTEND_PID 2>/dev/null
    exit 0
}
trap cleanup SIGINT SIGTERM

echo "1. Initializing SQLite Database..."
$PYTHON_BIN -c "from app.database import init_db; init_db()"

echo "2. Booting FastAPI Backend on port $BACKEND_PORT..."
$PYTHON_BIN main.py > backend.log 2>&1 &
BACKEND_PID=$!

echo "3. Booting Vite React Frontend on port $FRONTEND_PORT..."
cd frontend
npm run dev > ../frontend.log 2>&1 &
FRONTEND_PID=$!
cd ..

# Wait a second to allow servers to start
sleep 2

# Check if processes are running
if ps -p $BACKEND_PID > /dev/null && ps -p $FRONTEND_PID > /dev/null; then
    echo "================================================================="
    echo "  SUCCESS: Both services are running locally!"
    echo "  - Backend API: http://localhost:$BACKEND_PORT"
    echo "  - Frontend Dashboard: http://localhost:$FRONTEND_PORT"
    echo "================================================================="
    echo "Logs are available in backend.log and frontend.log"
    echo "Press Ctrl+C to terminate both servers."
    
    # Open browser on macOS
    if command -v open > /dev/null; then
        open "http://localhost:$FRONTEND_PORT"
    fi
    
    # Keep script active
    wait
else
    echo "ERROR: Failed to start one or both servers."
    echo "Please check backend.log and frontend.log for details."
    cleanup
fi
