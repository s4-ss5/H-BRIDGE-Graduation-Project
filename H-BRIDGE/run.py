"""
H-BRIDGE Master All-in-One Launcher
Runs the complete H-BRIDGE system (Backend API + Frontend Banking Portal) in a single command.
Automatically opens your browser to http://127.0.0.1:8000 when ready.
"""

import os
import sys
import time
import subprocess
import webbrowser
import socket
import threading
from pathlib import Path

# Paths
ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIR = ROOT_DIR / "frontend"

# Ensure backend root is in PYTHONPATH
sys.path.insert(0, str(BACKEND_DIR))

def is_port_in_use(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex((host, port)) == 0

def free_port_if_needed(port: int = 8000):
    if is_port_in_use(port):
        print(f"[*] Port {port} is in use. Cleaning up previous instance...")
        if sys.platform == "win32":
            try:
                out = subprocess.check_output(f'netstat -ano | findstr :{port}', shell=True, text=True)
                for line in out.strip().splitlines():
                    if "LISTENING" in line:
                        parts = line.strip().split()
                        pid = parts[-1]
                        if pid.isdigit() and int(pid) != os.getpid():
                            subprocess.run(f"taskkill /F /PID {pid}", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                time.sleep(1)
            except Exception:
                pass

def wait_for_port(port: int, timeout: float = 15.0, host: str = "127.0.0.1") -> bool:
    start_time = time.time()
    while time.time() - start_time < timeout:
        if is_port_in_use(port, host):
            return True
        time.sleep(0.3)
    return False

def print_banner():
    print("=" * 72)
    print("        H-BRIDGE: HYBRID BEHAVIORAL VERIFICATION ENGINE")
    print("             Desktop Banking Simulation & Security SOC")
    print("=" * 72)
    print("Initializing complete application stack...")

def _ensure_project_venv():
    """Re-launches with the project-local virtual environment (env/.venv) when available."""
    if os.environ.get("_HBRIDGE_VENV_ACTIVE") == "1":
        return
    for venv_name in ("env", ".venv"):
        venv_dir = ROOT_DIR / venv_name
        venv_py = venv_dir / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
        if venv_py.exists() and Path(sys.prefix).resolve() != venv_dir.resolve():
            child_env = os.environ.copy()
            child_env["_HBRIDGE_VENV_ACTIVE"] = "1"
            raise SystemExit(
                subprocess.run([str(venv_py), str(Path(__file__).resolve()), *sys.argv[1:]], env=child_env).returncode
            )


def main():
    _ensure_project_venv()
    print_banner()

    # Step 1: Check Python environment & Uvicorn
    try:
        import uvicorn
        import fastapi
    except ImportError:
        print("[!] Required Python packages not found. Installing backend dependencies...")
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", str(BACKEND_DIR / "requirements.txt")], check=True)
        import uvicorn

    # Step 2: Ensure port 8000 is free
    free_port_if_needed(8000)

    # Step 3: Try starting Vite dev server in background if node/npm exists
    vite_process = None
    node_paths = ["C:\\Program Files\\nodejs", "C:\\Program Files (x86)\\nodejs"]
    for p in node_paths:
        if os.path.exists(p) and p not in os.environ.get("PATH", ""):
            os.environ["PATH"] = p + os.pathsep + os.environ.get("PATH", "")

    npm_cmd = "npm.cmd" if sys.platform == "win32" else "npm"
    try:
        npm_check = subprocess.run([npm_cmd, "--version"], capture_output=True, text=True, shell=True)
        if npm_check.returncode == 0:
            print("[+] Node.js detected. Launching Vite dev server on port 5173...")
            vite_process = subprocess.Popen(
                f"{npm_cmd} run dev",
                cwd=str(FRONTEND_DIR),
                shell=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
    except Exception:
        pass

    # Step 4: Launch browser in a background thread once server is ready
    def open_browser():
        if wait_for_port(8000, timeout=15.0):
            time.sleep(0.5)
            target_url = "http://127.0.0.1:8000"
            print(f"\n[+] Opening browser to H-BRIDGE Banking Portal: {target_url}\n")
            webbrowser.open(target_url)

    threading.Thread(target=open_browser, daemon=True).start()

    print("\n" + "-" * 72)
    print("  ALL SERVICES READY TO TEST:")
    print("  -> Web Portal:         http://127.0.0.1:8000  (and http://localhost:5173)")
    print("  -> Swagger API Docs:   http://127.0.0.1:8000/docs")
    print("")
    print("  DEMO CREDENTIALS:")
    print("  -> Username:           alex.vance")
    print("  -> Password:           BankPass123!")
    print("  (You can also click the 'Alex Vance' quick-fill button on the login screen)")
    print("-" * 72)
    print("Press Ctrl+C at any time to stop all servers.\n")

    try:
        # Run FastAPI app (serves API endpoints + the pre-compiled React frontend)
        uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=False, app_dir=str(BACKEND_DIR))
    except KeyboardInterrupt:
        print("\nStopping H-BRIDGE servers...")
    finally:
        if vite_process:
            try:
                vite_process.terminate()
            except Exception:
                pass
        print("H-BRIDGE shutdown complete.")

if __name__ == "__main__":
    main()
