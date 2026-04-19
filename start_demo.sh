#!/bin/bash
# GuardIQ Quickstart Demo Script

echo "====================================="
echo " Starting GuardIQ Hackathon Demo     "
echo "====================================="

echo "1) Starting Database & Redis via Docker Compose..."
if command -v docker-compose &> /dev/null; then
    docker-compose up -d
else
    docker compose up -d
fi

echo "2) Waiting for services to initialize (5s)..."
sleep 5

echo "3) Booting FastAPI Backend..."
# We use uvicorn directly so we can grab the process ID easily
source venv/bin/activate && uvicorn main:app --host 0.0.0.0 --port 8000 --reload &
API_PID=$!

echo "4) Booting React Dashboard..."
cd guardiq-dashboard && npm run dev &
UI_PID=$!

echo ""
echo "✅ SUCCESS! Services are live:"
echo "   🛡️  Backend / Swagger: http://localhost:8000/docs"
echo "   💻 NOC Dashboard:   http://localhost:5173"
echo ""
echo "Press [Ctrl+C] to safely shutdown the demo."

# Trap Ctrl+C to gracefully shut everything down
trap 'echo -e "\nShutting down GuardIQ services..."; kill $API_PID $UI_PID; cd .. && docker-compose stop; exit' INT

# Keep script running to listen for Ctrl+C
wait
