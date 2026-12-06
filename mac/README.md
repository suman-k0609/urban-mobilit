# macOS Entry Point — Urban Mobility

This directory (`mac/`) contains isolated macOS tooling and scripts to run the **AI-Driven Sustainable Urban Mobility Platform** seamlessly on macOS while preserving the root project in a 100% Windows-native state.

---

## 🚀 How to Run on Mac

You have two launch options:

### Option 1: Native macOS Runner (Recommended & Fastest)

Runs the backend and frontend directly on your Mac.

```bash
./mac/start.sh
```

**What it does:**
1. Backs up the Windows `frontend/node_modules` into `mac/.windows_node_modules` and activates Mac-native binaries.
2. Uses an isolated Python virtualenv (`mac/.venv`) with all ML & API dependencies.
3. Concurrently launches **FastAPI** (`:8000`) and **Vite** (`:5173`).
4. Automatically opens `http://localhost:5173` in your browser.
5. **When you press `Ctrl+C`**: Automatically stops the servers and **restores the original Windows `node_modules`**.

---

### Option 2: Docker Mode (Zero Host Alterations)

Runs the entire stack inside Linux containers with live code reloading.

```bash
./mac/docker-start.sh
```

To stop containers:
```bash
docker compose -f mac/docker-compose.yml down
```

---

## 🧹 Zero-Trace Deletion

If you ever want to delete this `mac` folder so that **no trace of macOS exists**:

1. Run the clean script:
   ```bash
   ./mac/clean.sh
   ```
2. Delete the `mac` folder:
   ```bash
   rm -rf mac
   ```

The project will be in its pristine, native Windows state (`start.bat` for Windows users).

