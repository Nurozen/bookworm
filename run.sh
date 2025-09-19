#!/bin/bash

# Bookworm Agents - Development Runner
echo "🤖 Starting Bookworm Agents..."
echo "================================="

# Clean up old temporary directories
echo "🧹 Cleaning up temporary directories..."
rm -rf temp_books book_output pdf_output

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Install backend dependencies
echo "📚 Installing backend dependencies..."
pip install -r requirements.txt

# Start backend in background
echo "🚀 Starting backend server on port 8000..."
python api.py &
BACKEND_PID=$!

# Wait a moment for backend to start
sleep 3

# Change to frontend directory and start frontend
echo "🌐 Starting frontend server on port 3000..."
cd frontend
npm install
npm run dev &
FRONTEND_PID=$!

echo ""
echo "✅ Both servers are running!"
echo "📖 Frontend: http://localhost:3000"
echo "🔧 Backend API: http://localhost:8000"
echo "📖 API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop both servers"

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "🛑 Stopping servers..."
    kill $BACKEND_PID 2>/dev/null
    kill $FRONTEND_PID 2>/dev/null
    exit 0
}

# Set up cleanup on interrupt
trap cleanup SIGINT SIGTERM

# Wait for processes
wait
