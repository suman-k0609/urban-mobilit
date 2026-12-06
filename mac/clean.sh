#!/usr/bin/env bash
# ==============================================================================
# Urban Mobility - macOS Cleanup Script
# ==============================================================================
# Prepares the repository for deletion of the 'mac' folder.
# Restores original Windows node_modules, cleans all Mac .DS_Store files,
# and resets everything so zero Mac traces remain on the Windows project.
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo "=================================================="
echo "    Urban Mobility - macOS Clean & Reset Tool     "
echo "=================================================="

# 1. Restore Windows node_modules if swapped
if [ -d "${SCRIPT_DIR}/.windows_node_modules" ]; then
  echo "🔄 Restoring original Windows node_modules to frontend/node_modules..."
  rm -rf "${ROOT_DIR}/frontend/node_modules" 2>/dev/null || true
  mv "${SCRIPT_DIR}/.windows_node_modules" "${ROOT_DIR}/frontend/node_modules"
  echo "   ✅ Restored Windows node_modules."
fi

# 2. Remove cached Mac node_modules
if [ -d "${SCRIPT_DIR}/.mac_node_modules" ]; then
  echo "🗑️  Removing cached macOS node_modules in mac/..."
  rm -rf "${SCRIPT_DIR}/.mac_node_modules"
fi

# 3. Remove Mac virtual environment
if [ -d "${SCRIPT_DIR}/.venv" ]; then
  echo "🐍 Removing mac/.venv virtual environment..."
  rm -rf "${SCRIPT_DIR}/.venv"
fi

# 4. Remove all macOS .DS_Store files from entire repository
echo "🧹 Cleaning macOS .DS_Store files from repository..."
find "${ROOT_DIR}" -name ".DS_Store" -delete 2>/dev/null || true

# 5. Clean Python bytecode caches
echo "🧹 Cleaning Python __pycache__ bytecode..."
find "${ROOT_DIR}/backend" -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true

echo ""
echo "=================================================="
echo "  ✅ REPOSITORY IS 100% WINDOWS PRISTINE!         "
echo "=================================================="
echo "  All original Windows files & node_modules are intact."
echo "  You can now safely delete the mac folder anytime:"
echo "    rm -rf mac"
echo "=================================================="

