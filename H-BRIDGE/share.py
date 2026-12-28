"""
H-BRIDGE Instant Internet Sharing Link Generator
Generates a secure, public HTTPS link via Cloudflare Tunnel so anyone on the
internet can access your H-BRIDGE banking simulation without installation or port forwarding.
"""

import os
import sys
import time
import subprocess
import re
import socket
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
CLOUDFLARED_PATH = Path(os.environ.get("LOCALAPPDATA", "")) / "HBRIDGE" / "cloudflared.exe"
LINK_FILE = ROOT_DIR / "SHARE_LINK.txt"

def is_port_open(port=8000, host="127.0.0.1"):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1.0)
        return s.connect_ex((host, port)) == 0

def main():
    print("=" * 72)
    print("      H-BRIDGE: HYBRID BEHAVIORAL VERIFICATION ENGINE")
    print("               Public Internet Sharing Service")
    print("=" * 72)

    # 1. Check if backend server is running
    if not is_port_open(8000):
        print("[!] Backend port 8000 is not currently active.")
        print("[*] Launching H-BRIDGE server stack (run.py)...")
        subprocess.Popen([sys.executable, str(ROOT_DIR / "run.py")], cwd=str(ROOT_DIR))
        time.sleep(3)

    if not CLOUDFLARED_PATH.exists():
        print(f"[!] Cloudflared not found at {CLOUDFLARED_PATH}")
        sys.exit(1)

    print("[*] Establishing secure HTTPS tunnel through Cloudflare edge network...")
    cmd = [str(CLOUDFLARED_PATH), "tunnel", "--url", "http://127.0.0.1:8000"]
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )

    tunnel_url = None
    start = time.time()
    while time.time() - start < 25:
        line = proc.stdout.readline()
        if not line:
            time.sleep(0.1)
            continue
        m = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", line)
        if m:
            tunnel_url = m.group(0)
            break

    if not tunnel_url:
        print("[X] Could not establish Cloudflare tunnel within 25 seconds.")
        proc.terminate()
        sys.exit(1)

    # Save to file
    with open(LINK_FILE, "w", encoding="utf-8") as f:
        f.write(f"H-BRIDGE Public Internet Sharing Link:\n{tunnel_url}\n")

    print("\n" + "=" * 72)
    print("  SUCCESS! YOUR PROJECT IS LIVE ON THE PUBLIC INTERNET:")
    print("=" * 72)
    print(f"\n  PUBLIC LINK:  {tunnel_url}\n")
    print("-" * 72)
    print("  SHARE THIS LINK WITH YOUR FRIEND.")
    print("  They can open it on their phone, laptop, or any computer worldwide.")
    print("")
    print("  DEMO LOGIN CREDENTIALS:")
    print("  * Customer Portal (Alex Vance):")
    print("      Username: alex.vance")
    print("      Password: BankPass123!")
    print("  * Admin & SOC Portal (Ali Alhawany):")
    print("      Username: ali alhawany 112")
    print("      Password: ali 1234567")
    print("=" * 72)
    print("Keep this window open to keep the link active. Press Ctrl+C to stop.\n")

    try:
        while True:
            line = proc.stdout.readline()
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nStopping tunnel...")
        proc.terminate()
        print("Tunnel closed.")

if __name__ == "__main__":
    main()
