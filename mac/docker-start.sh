#!/usr/bin/env bash
# ==============================================================================
# Urban Mobility - Docker Launcher for macOS
# ==============================================================================
# Runs the entire platform inside isolated Docker containers.
# Zero contamination to host files (no host node_modules or venv altered).
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo "=================================================="
echo "   Urban Mobility - Docker Launcher for macOS     "
echo "=================================================="

# Check if docker is installed
if ! command -v docker &> /dev/null; then
  echo "❌ Error: Docker is not installed or not in PATH."
  echo "   Please install Docker Desktop or use ./mac/start.sh for native launch."
  exit 1
fi

# Check if Docker daemon is running
if ! docker info &> /dev/null; then
  echo "❌ Error: Docker daemon is not running."
  echo "   Please start Docker Desktop and run this script again,"
  echo "   or use ./mac/start.sh for native local launch."
  exit 1
fi

echo "🐳 Building & starting containers..."
cd "${SCRIPT_DIR}"
docker compose -f docker-compose.yml up --build -d

echo ""
echo "⏳ Waiting for services to initialize..."
sleep 3

echo ""
echo "✅ Urban Mobility is running in Docker!"
echo "  - Backend  : http://localhost:8000"
echo "  - Frontend : http://localhost:5173"
echo "  - API Docs : http://localhost:8000/docs"
echo ""
echo "Opening browser at http://localhost:5173 ..."
open "http://localhost:5173" || true

echo ""
echo "To view live logs:    docker compose -f mac/docker-compose.yml logs -f"
echo "To stop containers:   docker compose -f mac/docker-compose.yml down"

