#!/bin/bash

# 1. Create/activate virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

source venv/bin/activate

# 2. Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Install Playwright browsers (required for dynamic scraping)
echo "Installing Playwright browsers..."
playwright install chromium

# 3. Start web server
echo "Starting server on http://localhost:8000"
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload