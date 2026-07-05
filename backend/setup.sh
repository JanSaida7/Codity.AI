#!/bin/bash

# Setup and Verification Script for Codity AI Backend
# Run this from the backend directory

echo "=========================================="
echo "Codity AI - Backend Setup and Verification"
echo "=========================================="
echo ""

# Step 1: Check Python
echo "Step 1: Checking Python version..."
python --version
if [ $? -ne 0 ]; then
    echo "❌ Python not found. Install Python 3.12+"
    exit 1
fi
echo "✅ Python OK"
echo ""

# Step 2: Create virtual environment (if needed)
if [ ! -d "venv" ]; then
    echo "Step 2: Creating virtual environment..."
    python -m venv venv
    echo "✅ Virtual environment created"
else
    echo "Step 2: Virtual environment already exists"
fi
echo ""

# Step 3: Activate virtual environment
echo "Step 3: Activating virtual environment..."
source venv/bin/activate  # On Windows: venv\Scripts\activate
echo "✅ Virtual environment activated"
echo ""

# Step 4: Install dependencies
echo "Step 4: Installing dependencies..."
pip install -q -r requirements.txt
if [ $? -eq 0 ]; then
    echo "✅ Dependencies installed"
else
    echo "❌ Failed to install dependencies"
    exit 1
fi
echo ""

# Step 5: Create .env file if not exists
if [ ! -f ".env" ]; then
    echo "Step 5: Creating .env file..."
    cp .env.example .env
    echo "✅ .env file created. Edit with your settings if needed."
else
    echo "Step 5: .env file already exists"
fi
echo ""

# Step 6: Start PostgreSQL
echo "Step 6: Starting PostgreSQL with Docker..."
docker-compose up postgres -d
sleep 3  # Wait for postgres to start
echo "✅ PostgreSQL started"
echo ""

# Step 7: Run verification
echo "Step 7: Verifying setup..."
python verify_setup.py
echo ""

# Step 8: Initialize database
echo "Step 8: Initializing database..."
cd app/database/migrations
alembic upgrade head
if [ $? -eq 0 ]; then
    echo "✅ Database initialized"
else
    echo "⚠️  Database initialization failed (this may be expected on first run)"
fi
cd ../../../
echo ""

echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "To start the API server, run:"
echo "  python run_dev.py"
echo ""
echo "API will be available at:"
echo "  http://localhost:8000"
echo "  Docs: http://localhost:8000/docs"
echo ""
