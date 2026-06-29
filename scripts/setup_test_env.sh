#!/bin/bash

# Setup script for local testing environment

echo "Setting up local testing environment..."

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r source/requirements.txt

# Set environment variables for testing
export AWS_DEFAULT_REGION=us-east-1
export AWS_PROFILE=default

# Create test data directory if it doesn't exist
mkdir -p test_data

echo "Environment setup complete!"
echo "To activate: source venv/bin/activate"
echo "To test: python test_local.py"
