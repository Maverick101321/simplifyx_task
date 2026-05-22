#!/bin/bash
# run.sh — Start the Enterprise RAG backend

set -e

if [ -z "$MISTRAL_API_KEY" ]; then
  echo "⚠️  Warning: MISTRAL_API_KEY not set. Responses will be degraded."
  echo "   Set it with: export MISTRAL_API_KEY=your_key_here"
fi

# Activate venv if it exists
if [ -d "venv" ]; then
  source venv/bin/activate
fi

echo "============================================"
echo " Starting Enterprise RAG Backend"
echo " API:      http://localhost:8000"
echo " API Docs: http://localhost:8000/docs"
echo " Frontend: Open frontend/index.html in browser"
echo "============================================"

cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
