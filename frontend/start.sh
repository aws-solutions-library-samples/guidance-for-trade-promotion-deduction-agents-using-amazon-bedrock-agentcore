#!/bin/bash

echo "🚀 Starting Trade Promotion Deduction Agent Frontend..."
echo ""

if [ ! -d "node_modules" ]; then
    echo "📦 Installing dependencies..."
    npm install
    echo ""
fi

echo "▶️  Starting development server..."
npm start
