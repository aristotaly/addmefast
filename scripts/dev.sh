#!/bin/bash
set -e

echo "Starting ShopAssist Dev Environment..."

# 1. Start Docker services (pg, redis)
docker-compose up -d

# 2. Start Backend (in background or new tab)
echo "Starting Backend..."
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
# Run migrations
alembic upgrade head
# Run server
uvicorn shopassist.main:app --reload --port 8000 &
BACKEND_PID=$!
cd ..

# 3. Start Frontend
echo "Starting Frontend..."
cd frontend
npm install
npm run dev &
FRONTEND_PID=$!
cd ..

echo "ShopAssist running!"
echo "Backend: http://localhost:8000"
echo "Frontend: http://localhost:3000"

# Trap kill
trap "kill $BACKEND_PID $FRONTEND_PID; docker-compose down" SIGINT

wait
