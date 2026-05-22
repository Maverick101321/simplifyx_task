#!/bin/bash
# setup.sh — One-command setup for Enterprise RAG System

set -e
echo "============================================"
echo " Enterprise RAG Intelligence System Setup"
echo "============================================"

# Pick Python 3.10+ because mistralai==2.4.0 requires it.
if command -v python3.10 &>/dev/null; then
  PYTHON_BIN="python3.10"
elif command -v python3.11 &>/dev/null; then
  PYTHON_BIN="python3.11"
elif command -v python3.12 &>/dev/null; then
  PYTHON_BIN="python3.12"
elif command -v python3 &>/dev/null; then
  PYTHON_BIN="python3"
else
  echo "❌ Python 3.10+ is required. Please install Python 3.10 or newer."
  exit 1
fi

if ! "$PYTHON_BIN" - <<'PY'
import sys
raise SystemExit(0 if sys.version_info >= (3, 10) else 1)
PY
then
  echo "❌ $PYTHON_BIN is too old. This project needs Python 3.10+."
  echo "   Try running with Python 3.10 installed, e.g. python3.10 -m venv venv"
  exit 1
fi

echo "Using $($PYTHON_BIN --version)"

# Create virtual environment
echo ""
echo "1. Creating virtual environment..."
if [ -d "venv" ]; then
  echo "   Existing venv found; recreating it with $PYTHON_BIN."
  "$PYTHON_BIN" -m venv --clear venv
else
  "$PYTHON_BIN" -m venv venv
fi
source venv/bin/activate

# Install dependencies
echo ""
echo "2. Installing dependencies (this may take ~2 minutes)..."
python -m pip install -q --upgrade pip
python -m pip install -q -r requirements.txt
echo "✅ Dependencies installed."

# Check for Mistral API key
echo ""
if [ -z "$MISTRAL_API_KEY" ]; then
  echo "3. ⚠️  MISTRAL_API_KEY not set."
  echo "   Set it with: export MISTRAL_API_KEY=your_key_here"
  echo "   Then re-run: bash run.sh"
else
  echo "3. ✅ MISTRAL_API_KEY is set."
fi

# Run ingestion
echo ""
echo "4. Running data ingestion pipeline..."
cd backend
export ANONYMIZED_TELEMETRY=False
python ingest.py
cd ..
echo "✅ Data ingested into ChromaDB."

echo ""
echo "============================================"
echo " Setup complete! Run the app with:"
echo "   source venv/bin/activate"
echo "   bash run.sh"
echo "============================================"
