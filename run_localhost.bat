@echo off
title Offline Resume Parser & Faculty Evaluation System

echo =================================================================
echo   OFFLINE RESUME PARSER & FACULTY EVALUATION SYSTEM BOOTSTRAPPER  
echo =================================================================

echo 1. Initializing SQLite Database...
python -c "from app.database import init_db; init_db()"

echo 2. Starting FastAPI Backend Server on port 8000...
start /B python main.py

echo 3. Starting Vite React Frontend Dashboard on port 5173...
cd frontend
start /B npm run dev
cd ..

echo =================================================================
echo   SUCCESS: Servers started in the background!
echo   - Backend API: http://localhost:8000
echo   - Frontend Dashboard: http://localhost:5173
echo =================================================================
echo To stop the servers, close this command prompt window.
echo Opening browser...
start http://localhost:5173

pause
