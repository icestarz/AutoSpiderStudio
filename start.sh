#!/bin/bash
echo "Starting AutoSpider Studio..."
echo

echo "Installing backend dependencies..."
cd backend
pip install -r requirements.txt -q

echo "Starting backend on port 8000..."
uvicorn main:app --reload --port 8000 &
BACKEND_PID=$!

cd ../frontend

echo "Installing frontend dependencies..."
npm install -q

echo "Starting frontend on port 3000..."
npm run dev &

echo
echo "Backend: http://localhost:8000"
echo "Frontend: http://localhost:3000"
echo
echo "Press Ctrl+C to stop all services"

trap "kill $BACKEND_PID 2>/dev/null" EXIT
wait
