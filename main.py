#!/usr/bin/env python3
"""
Start script untuk System Ticketing
Membaca APP_ENV dari .env di root project:
  - development : frontend dev server (bun run dev) + backend uvicorn --reload
  - production  : frontend build lalu serve + backend uvicorn tanpa reload + debug off
"""

import subprocess
import sys
import os
import signal
import threading

# ── Path ────────────────────────────────────────────────────
ROOT_DIR     = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(ROOT_DIR, "Frontend")
BACKEND_DIR  = os.path.join(ROOT_DIR, "backend")
VENV_PYTHON  = os.path.join(BACKEND_DIR, "venv", "bin", "python")

# ── Warna terminal ──────────────────────────────────────────
GREEN  = "\033[92m"
BLUE   = "\033[94m"
YELLOW = "\033[93m"
RED    = "\033[91m"
CYAN   = "\033[96m"
RESET  = "\033[0m"
BOLD   = "\033[1m"

processes = []


# ── Baca .env root ──────────────────────────────────────────
def load_root_env():
    """Baca file .env di root project secara manual (tanpa dependensi)."""
    env_file = os.path.join(ROOT_DIR, ".env")
    env_vars = {}
    if os.path.isfile(env_file):
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, val = line.partition("=")
                env_vars[key.strip()] = val.strip()
    return env_vars


# ── Banner ──────────────────────────────────────────────────
def print_banner(app_env: str):
    env_label = (
        f"{GREEN}● PRODUCTION{RESET}" if app_env == "production"
        else f"{YELLOW}● DEVELOPMENT{RESET}"
    )
    print(f"""
{CYAN}{BOLD}╔══════════════════════════════════════════╗
║       System Ticketing Dev Server        ║
╚══════════════════════════════════════════╝{RESET}
  Mode : {env_label}
""")


# ── Stream output proses ────────────────────────────────────
def stream_output(proc, label, color):
    for line in iter(proc.stdout.readline, b""):
        text = line.decode("utf-8", errors="replace").rstrip()
        if text:
            print(f"{color}{BOLD}[{label}]{RESET} {text}")
    for line in iter(proc.stderr.readline, b""):
        text = line.decode("utf-8", errors="replace").rstrip()
        if text:
            print(f"{color}{BOLD}[{label}]{RESET} {RED}{text}{RESET}")


# ── Frontend ────────────────────────────────────────────────
def start_frontend(is_prod: bool):
    if is_prod:
        # Production: build dulu, lalu serve hasil build
        print(f"{BLUE}{BOLD}[FRONTEND]{RESET} Mode PRODUCTION — memulai build...")
        build = subprocess.run(
            ["bun", "run", "build"],
            cwd=FRONTEND_DIR,
            env={**os.environ, "NODE_ENV": "production"},
        )
        if build.returncode != 0:
            print(f"{RED}[FRONTEND]{RESET} Build gagal! Periksa error di atas.")
            shutdown()

        print(f"{BLUE}{BOLD}[FRONTEND]{RESET} Build selesai. Menjalankan server production (port 3000)...")
        cmd = ["bun", "run", "start"]
        env_extra = {"NODE_ENV": "production"}
    else:
        print(f"{BLUE}{BOLD}[FRONTEND]{RESET} Mode DEVELOPMENT — memulai Vite dev server (port 5173)...")
        cmd = ["bun", "run", "dev"]
        env_extra = {"NODE_ENV": "development"}

    proc = subprocess.Popen(
        cmd,
        cwd=FRONTEND_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env={**os.environ, **env_extra},
    )
    processes.append(proc)
    threading.Thread(
        target=stream_output, args=(proc, "FRONTEND", BLUE), daemon=True
    ).start()
    return proc


# ── Backend ─────────────────────────────────────────────────
def start_backend(is_prod: bool):
    python_exec = VENV_PYTHON if os.path.exists(VENV_PYTHON) else sys.executable

    # Pilih .env yang sesuai
    env_file = (
        os.path.join(BACKEND_DIR, ".env.production") if is_prod
        else os.path.join(BACKEND_DIR, ".env")
    )

    # Baca konfigurasi dari env file backend
    be_env = {}
    if os.path.isfile(env_file):
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, _, v = line.partition("=")
                be_env[k.strip()] = v.strip()

    host   = be_env.get("BACKEND_HOST", "0.0.0.0")
    port   = be_env.get("BACKEND_PORT", "8080" if is_prod else "8000")
    reload = be_env.get("RELOAD", "False" if is_prod else "True")

    uvicorn_cmd = [
        python_exec, "-m", "uvicorn", "main:app",
        "--host", host,
        "--port", port,
    ]

    if reload.lower() == "true":
        uvicorn_cmd.append("--reload")

    if is_prod:
        # Production: workers lebih banyak, no access log ke stderr
        uvicorn_cmd += ["--workers", "4", "--no-access-log"]
        print(f"{GREEN}{BOLD}[BACKEND]{RESET}  Mode PRODUCTION — port {port}, workers 4, debug OFF")
    else:
        print(f"{GREEN}{BOLD}[BACKEND]{RESET}  Mode DEVELOPMENT — port {port}, reload ON, debug ON")

    proc = subprocess.Popen(
        uvicorn_cmd,
        cwd=BACKEND_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env={**os.environ, **be_env},
    )
    processes.append(proc)
    threading.Thread(
        target=stream_output, args=(proc, "BACKEND ", GREEN), daemon=True
    ).start()
    return proc


# ── Shutdown ────────────────────────────────────────────────
def shutdown(signum=None, frame=None):
    print(f"\n{YELLOW}{BOLD}[INFO]{RESET} Menghentikan semua server...")
    for proc in processes:
        try:
            proc.terminate()
        except Exception:
            pass
    for proc in processes:
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
    print(f"{GREEN}{BOLD}[INFO]{RESET} Semua server berhasil dihentikan.")
    sys.exit(0)


# ── Main ────────────────────────────────────────────────────
def main():
    root_env = load_root_env()
    app_env  = root_env.get("APP_ENV", "development").lower()
    is_prod  = app_env == "production"

    print_banner(app_env)

    signal.signal(signal.SIGINT,  shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    # Validasi direktori
    for name, path in [("Frontend/", FRONTEND_DIR), ("backend/", BACKEND_DIR)]:
        if not os.path.isdir(path):
            print(f"{RED}[ERROR]{RESET} Folder '{name}' tidak ditemukan!")
            sys.exit(1)

    # Info URL
    fe_port = "3000" if is_prod else "5173"
    be_port = "8080" if is_prod else "8000"
    print(f"{CYAN}  Frontend  : http://localhost:{fe_port}{RESET}")
    print(f"{CYAN}  Backend   : http://localhost:{be_port}{RESET}")
    print(f"{CYAN}  API Docs  : http://localhost:{be_port}/docs{RESET}")
    print(f"{YELLOW}  Tekan Ctrl+C untuk menghentikan semua server.\n{RESET}")

    # Start
    fe_proc = start_frontend(is_prod)
    be_proc = start_backend(is_prod)

    # Monitor crash
    import time
    while True:
        if fe_proc.poll() is not None:
            print(f"{RED}{BOLD}[FRONTEND]{RESET} Server berhenti tiba-tiba (kode: {fe_proc.returncode})")
            shutdown()
        if be_proc.poll() is not None:
            print(f"{RED}{BOLD}[BACKEND]{RESET}  Server berhenti tiba-tiba (kode: {be_proc.returncode})")
            shutdown()
        time.sleep(1)


if __name__ == "__main__":
    main()
