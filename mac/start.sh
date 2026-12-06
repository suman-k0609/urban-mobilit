#!/usr/bin/env bash
# ==============================================================================
# Urban Mobility - Windows Command Masking Runner for macOS
# ==============================================================================
# This script does NOT create separate logic for Mac.
# Instead, it directly parses and MASKS the commands inside 'start.bat'
# (the single source of truth for Windows) and executes them on macOS.
#
# Translations performed at runtime:
#   %~dp0               -> Root directory path
#   python              -> mac/.venv/bin/python
#   cmd /k "..."        -> Evaluated in background subshell
#   timeout /t N        -> sleep N
#   start http://...    -> open http://...
#
# When this script exits (Ctrl+C), it automatically restores the Windows
# node_modules and cleans any Mac caches.
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
BAT_FILE="${ROOT_DIR}/start.bat"

BACKEND_PID=""
FRONTEND_PID=""
SWAPPED_MODULES=false

cleanup() {
  echo ""
  echo "🛑 [Mask Runner] Intercepted stop signal. Shutting down masked processes..."

  if [ -n "${BACKEND_PID}" ] && kill -0 "${BACKEND_PID}" 2>/dev/null; then
    kill "${BACKEND_PID}" 2>/dev/null || true
  fi

  if [ -n "${FRONTEND_PID}" ] && kill -0 "${FRONTEND_PID}" 2>/dev/null; then
    kill "${FRONTEND_PID}" 2>/dev/null || true
  fi

  # Restore Windows node_modules if backup exists
  if [ -d "${SCRIPT_DIR}/.windows_node_modules" ]; then
    echo "🔄 [Mask Runner] Restoring original Windows node_modules to frontend/..."
    if [ -d "${ROOT_DIR}/frontend/node_modules" ]; then
      rm -rf "${SCRIPT_DIR}/.mac_node_modules" 2>/dev/null || true
      mv "${ROOT_DIR}/frontend/node_modules" "${SCRIPT_DIR}/.mac_node_modules"
    fi
    mv "${SCRIPT_DIR}/.windows_node_modules" "${ROOT_DIR}/frontend/node_modules"
    echo "✅ [Mask Runner] Original Windows node_modules restored."
  fi

  find "${ROOT_DIR}" -name ".DS_Store" -delete 2>/dev/null || true
  echo "🏁 [Mask Runner] Complete. Repository remains 100% Windows native."
  exit 0
}

trap cleanup INT TERM EXIT

echo "=================================================="
echo "   Urban Mobility — Windows Command Mask Runner   "
echo "=================================================="
echo "Source of Truth: ${BAT_FILE}"
echo ""

if [ ! -f "${BAT_FILE}" ]; then
  echo "❌ Error: start.bat not found at ${BAT_FILE}"
  exit 1
fi

# 1. Ensure node_modules compatibility
if [ -d "${ROOT_DIR}/frontend/node_modules" ]; then
  if [ -d "${ROOT_DIR}/frontend/node_modules/@oxlint/binding-win32-x64-msvc" ] || [ -f "${ROOT_DIR}/frontend/node_modules/.bin/vite.cmd" ]; then
    echo "📦 Backing up Windows node_modules -> mac/.windows_node_modules..."
    mv "${ROOT_DIR}/frontend/node_modules" "${SCRIPT_DIR}/.windows_node_modules"
    SWAPPED_MODULES=true

    if [ -d "${SCRIPT_DIR}/.mac_node_modules" ]; then
      echo "⚡ Restoring cached macOS node_modules..."
      mv "${SCRIPT_DIR}/.mac_node_modules" "${ROOT_DIR}/frontend/node_modules"
    else
      echo "📥 Installing macOS-compatible node_modules in frontend/..."
      (cd "${ROOT_DIR}/frontend" && npm install)
    fi
  fi
fi

# 2. Setup Python environment
VENV_DIR="${SCRIPT_DIR}/.venv"
if [ ! -d "${VENV_DIR}" ]; then
  echo "🐍 Setting up isolated Python virtual environment in mac/.venv..."
  if command -v uv &> /dev/null; then
    uv venv "${VENV_DIR}" --python 3.12
    uv pip install -r "${ROOT_DIR}/backend/requirements.txt" --python "${VENV_DIR}"
  else
    python3 -m venv "${VENV_DIR}"
    "${VENV_DIR}/bin/pip" install --upgrade pip
    "${VENV_DIR}/bin/pip" install -r "${ROOT_DIR}/backend/requirements.txt"
  fi
fi

export PATH="${VENV_DIR}/bin:${PATH}"

# 3. Read and execute masked commands from start.bat
echo "🔍 Parsing commands directly from start.bat..."

# Parse Backend Command from start.bat
BACKEND_CMD=$(grep -i 'uvicorn' "${BAT_FILE}" | sed -E 's/.*cmd \/k "(.*)"/\1/' | sed "s|%~dp0|${ROOT_DIR}/|g")

# Parse Frontend Command from start.bat
FRONTEND_CMD=$(grep -i 'npm run dev' "${BAT_FILE}" | sed -E 's/.*cmd \/k "(.*)"/\1/' | sed "s|%~dp0|${ROOT_DIR}/|g")

# Parse URL from start.bat
BROWSER_URL=$(grep -iE '^start http' "${BAT_FILE}" | awk '{print $2}')

# Parse timeout seconds if present
BACKEND_WAIT=$(grep -i -B1 'npm run dev' "${BAT_FILE}" | grep -i 'timeout' | awk '{print $3}' || echo "3")
if [ -z "${BACKEND_WAIT}" ]; then BACKEND_WAIT=3; fi

# Remove 'cd /d ' Windows flag if present
CLEAN_BACKEND_CMD=$(echo "${BACKEND_CMD}" | sed 's/cd \/d /cd /g')
CLEAN_FRONTEND_CMD=$(echo "${FRONTEND_CMD}" | sed 's/cd \/d /cd /g')

echo "  ▶ Masked Backend  : ${CLEAN_BACKEND_CMD}"
echo "  ▶ Masked Frontend : ${CLEAN_FRONTEND_CMD}"
echo "  ▶ Target URL      : ${BROWSER_URL}"
echo ""

# 4. Execute Backend
echo "🚀 [1/3] Executing masked Backend command from start.bat..."
(
  export PYTHONPATH="${ROOT_DIR}/backend"
  eval "${CLEAN_BACKEND_CMD}"
) &
BACKEND_PID=$!

echo "⏳ [2/3] Waiting ${BACKEND_WAIT}s as specified in start.bat..."
sleep "${BACKEND_WAIT}"

# 5. Execute Frontend
echo "💻 [3/3] Executing masked Frontend command from start.bat..."
(
  eval "${CLEAN_FRONTEND_CMD}"
) &
FRONTEND_PID=$!

sleep 2

# 6. Open Browser
if [ -n "${BROWSER_URL}" ]; then
  echo "🌐 Opening ${BROWSER_URL} in default browser..."
  open "${BROWSER_URL}" || true
fi

echo ""
echo "=================================================="
echo "  ✅ Both servers are running directly from start.bat!"
echo "  - Backend  : http://localhost:8000"
echo "  - Frontend : http://localhost:5173"
echo "  - API Docs : http://localhost:8000/docs"
echo "=================================================="
echo "  Press Ctrl+C to stop both servers & restore repo."
echo "=================================================="

wait "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
cleanup
