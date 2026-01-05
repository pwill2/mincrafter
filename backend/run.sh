#!/bin/bash
# Quick start script for Minecraft Helper API

echo "Starting Minecraft Helper API..."
echo "Make sure you have:"
echo "1. Created a .env file with your OPENAI_API_KEY"
echo "2. Installed dependencies: pip install -r requirements.txt"
echo ""
echo "Starting server on http://localhost:8000"
echo "API docs will be available at http://localhost:8000/docs"
echo ""

uvicorn app.main:app --reload

