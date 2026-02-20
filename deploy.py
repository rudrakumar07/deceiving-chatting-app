#!/usr/bin/env python3
"""
deploy.py — Modern Local development setup script.

Sets up everything needed to run the app on localhost:
  PostgreSQL, Redis, Python venv, .env, then launches uvicorn.

Tested on: Ubuntu 20.04+, Debian 11+, Kali Linux.

Usage:
    sudo python3 deploy.py              # interactive — prompts for values
    sudo python3 deploy.py --defaults   # non-interactive — uses all defaults
    sudo python3 deploy.py --run        # setup + immediately start the server
    sudo python3 deploy.py --status     # check if all services are running
    sudo python3 deploy.py --clean      # remove venv, .env, and optionally the DB
"""

import argparse
import os
import platform
import secrets
import shutil
import signal
import subprocess
import sys
import textwrap
import time
from pathlib import Path

# ──────────────────────────── constants ────────────────────────────

SCRIPT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = SCRIPT_DIR / "backend"
FRONTEND_DIR = SCRIPT_DIR / "frontend"
VENV_DIR = BACKEND_DIR / "venv"
ENV_FILE = BACKEND_DIR / ".env"

DEFAULT_CFG = {
    "db_name": "daily_observer",
    "db_user": "daily_observer",
    "db_pass": None,            # auto-generated if not provided
    "redis_url": "redis://127.0.0.1:6379/0",
    "api_host": "127.0.0.1",
    "api_port": 8000,
    "secret_key": None,         # auto-generated if not provided
    "admin_user": "admin",
    "admin_pass": "admin",
}

# ──────────────────────────── helpers ──────────────────────────────

RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
MAGENTA = "\033[95m"
BOLD = "\033[1m"
RESET = "\033[0m"


def log_step(msg: str):
    print(f"\n{BOLD}{CYAN}▸ {msg}{RESET}")


def log_ok(msg: str):
    print(f"  {GREEN}✔ {msg}{RESET}")


def log_warn(msg: str):
    print(f"  {YELLOW}⚠ {msg}{RESET}")


def log_err(msg: str):
    print(f"  {RED}✖ {msg}{RESET}", file=sys.stderr)


def log_info(msg: str):
    print(f"  {CYAN}ℹ {msg}{RESET}")


def run(cmd: str | list, check=True, capture=False, **kw):
    """Run a shell command. `cmd` can be a string (shell=True) or list."""
    shell = isinstance(cmd, str)
    opts = {"shell": shell, "check": check}
    if capture:
        opts["stdout"] = subprocess.PIPE
        opts["stderr"] = subprocess.PIPE
        opts["text"] = True
    opts.update(kw)
    try:
        return subprocess.run(cmd, **opts)
    except subprocess.CalledProcessError as e:
        if check:
            log_err(f"Command failed: {cmd}")
            if e.stderr:
                print(e.stderr)
            sys.exit(e.returncode)
        return e


def cmd_exists(name: str) -> bool:
    return shutil.which(name) is not None


def ensure_root():
    if os.geteuid() != 0:
        log_err("This script must be run as root (use sudo).")
        sys.exit(1)


def generate_secret(length=48) -> str:
    return secrets.token_urlsafe(length)


def load_config_from_env() -> dict:
    """Read values from .env."""
    cfg = dict(DEFAULT_CFG)
    if not ENV_FILE.exists():
        return cfg

    content = ENV_FILE.read_text()
    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            key, val = line.split("=", 1)
            if key == "DATABASE_URL":
                try:
                    # e.g. postgresql+asyncpg://user:pass@127.0.0.1:5432/dbname
                    parts = val.split("@")[0].split("//")[1].split(":")
                    cfg["db_user"] = parts[0]
                    cfg["db_pass"] = parts[1]
                    cfg["db_name"] = val.split("/")[-1]
                except: pass
            elif key == "REDIS_URL":
                cfg["redis_url"] = val
            elif key == "SECRET_KEY":
                cfg["secret_key"] = val
            elif key == "DEFAULT_ADMIN_USERNAME":
                cfg["admin_user"] = val
            elif key == "DEFAULT_ADMIN_PASSWORD":
                cfg["admin_pass"] = val
    return cfg

# ────────────────────── interactive prompts ────────────────────────

def prompt(label: str, default: str) -> str:
    val = input(f"  {label} [{default}]: ").strip()
    if not val:
        return default
    if val.lower() in ("y", "yes"):
        return default
    return val


def gather_config(use_defaults: bool) -> dict:
    cfg = dict(DEFAULT_CFG)
    cfg["db_pass"] = cfg["db_pass"] or generate_secret(16)
    cfg["secret_key"] = cfg["secret_key"] or generate_secret()

    if use_defaults:
        return cfg

    print(f"\n{MAGENTA}── Configuration ──{RESET}")
    cfg["db_name"]     = prompt("PostgreSQL database",     cfg["db_name"])
    cfg["db_user"]     = prompt("PostgreSQL user",         cfg["db_user"])
    cfg["db_pass"]     = prompt("PostgreSQL password",     cfg["db_pass"])
    cfg["redis_url"]   = prompt("Redis URL",               cfg["redis_url"])
    cfg["api_host"]    = prompt("Uvicorn host",            cfg["api_host"])
    cfg["api_port"]    = int(prompt("Uvicorn port",        str(cfg["api_port"])))
    cfg["secret_key"]  = prompt("App secret key",          cfg["secret_key"])
    cfg["admin_user"]  = prompt("Default admin username",  cfg["admin_user"])
    cfg["admin_pass"]  = prompt("Default admin password",  cfg["admin_pass"])
    return cfg

# ──────────────────── 1. system packages ───────────────────────────

def install_system_packages():
    log_step("Checking and installing system packages")
    
    # Detect package manager
    if not cmd_exists("apt-get"):
        log_warn("Non-Debian system detected. Please ensure postgres, redis, and python3-venv are installed.")
        return

    run("apt-get update -qq")
    packages = [
        "python3", "python3-venv", "python3-pip",
        "postgresql", "postgresql-contrib",
        "redis-server",
        "curl",
    ]
    
    log_info("Installing dependencies via apt-get...")
    run(f"apt-get install -y -qq {' '.join(packages)}")
    log_ok("System packages are ready")

# ──────────────────── 2. PostgreSQL ────────────────────────────────

def setup_postgres(db_name: str, db_user: str, db_pass: str):
    log_step("Configuring PostgreSQL")

    # Ensure service is running
    run("systemctl enable --now postgresql", check=False)

    # Wait for pg_isready if available
    if cmd_exists("pg_isready"):
        for _ in range(5):
            if run("pg_isready", check=False, capture=True).returncode == 0:
                break
            time.sleep(1)

    # Create role if missing
    result = run(
        f"sudo -u postgres psql -tAc \"SELECT 1 FROM pg_roles WHERE rolname='{db_user}'\"",
        capture=True, check=False,
    )
    if "1" not in (result.stdout or ""):
        run(f"sudo -u postgres psql -c \"CREATE ROLE {db_user} WITH LOGIN PASSWORD '{db_pass}'\"")
        log_ok(f"Created PostgreSQL role '{db_user}'")
    else:
        run(f"sudo -u postgres psql -c \"ALTER ROLE {db_user} WITH PASSWORD '{db_pass}'\"")
        log_ok(f"PostgreSQL role '{db_user}' synchronized")

    # Create database if missing
    result = run(
        f"sudo -u postgres psql -tAc \"SELECT 1 FROM pg_database WHERE datname='{db_name}'\"",
        capture=True, check=False,
    )
    if "1" not in (result.stdout or ""):
        run(f"sudo -u postgres psql -c \"CREATE DATABASE {db_name} OWNER {db_user}\"")
        log_ok(f"Created database '{db_name}'")
    else:
        log_ok(f"Database '{db_name}' already exists")

# ──────────────────── 3. Redis ─────────────────────────────────────

def setup_redis():
    log_step("Configuring Redis")
    # Try multiple service names
    for svc in ["redis-server", "redis"]:
        run(f"systemctl enable --now {svc}", check=False)
    
    # Verify ping
    if cmd_exists("redis-cli"):
        res = run("redis-cli ping", capture=True, check=False)
        if "PONG" in (res.stdout or ""):
            log_ok("Redis is alive and responding (PONG)")
        else:
            log_warn("Redis service started but not responding yet")
    else:
        log_ok("Redis service enabled")

# ──────────────────── 4. Python venv + deps ────────────────────────

def setup_venv():
    log_step("Managing Python Environment")
    req_file = BACKEND_DIR / "requirements.txt"

    if not VENV_DIR.exists():
        run(f"python3 -m venv {VENV_DIR}")
        log_ok(f"Virtual environment created: {VENV_DIR}")
    else:
        log_ok("Virtual environment exists")

    pip = VENV_DIR / "bin" / "pip"
    log_info("Installing requirements...")
    run(f"{pip} install --upgrade pip -q")
    run(f"{pip} install -r {req_file} -q")
    log_ok("All Python dependencies installed")

# ──────────────────── 5. .env file ─────────────────────────────────

def write_env(cfg: dict):
    log_step("Synchronizing .env")
    db_url = (
        f"postgresql+asyncpg://{cfg['db_user']}:{cfg['db_pass']}"
        f"@127.0.0.1:5432/{cfg['db_name']}"
    )
    content = textwrap.dedent(f"""\
        # AUTO-GENERATED BY deploy.py
        DATABASE_URL={db_url}
        REDIS_URL={cfg['redis_url']}
        SECRET_KEY={cfg['secret_key']}
        DEFAULT_ADMIN_USERNAME={cfg['admin_user']}
        DEFAULT_ADMIN_PASSWORD={cfg['admin_pass']}
    """)
    ENV_FILE.write_text(content)
    ENV_FILE.chmod(0o600)
    log_ok(f"Configuration saved to {ENV_FILE}")

# ──────────────────── 6. status check ──────────────────────────────

def check_status():
    log_step("System Status Check")
    
    # Postgres
    if cmd_exists("pg_isready"):
        pg_status = run("pg_isready", check=False, capture=True).returncode == 0
        print(f"  PostgreSQL : [{'OK' if pg_status else 'FAIL'}]")
    else:
        print("  PostgreSQL : [UNKNOWN] (pg_isready not found)")

    # Redis
    if cmd_exists("redis-cli"):
        red_status = "PONG" in (run("redis-cli ping", check=False, capture=True).stdout or "")
        print(f"  Redis      : [{'OK' if red_status else 'FAIL'}]")
    else:
        print("  Redis      : [UNKNOWN] (redis-cli not found)")

    # Venv
    print(f"  Virtual Env: [{'OK' if VENV_DIR.exists() else 'MISSING'}]")
    
    # .env
    print(f"  Config File: [{'OK' if ENV_FILE.exists() else 'MISSING'}]")

# ──────────────────── 7. run the server ────────────────────────────

def run_server(cfg: dict):
    log_step("Launching Application Server")
    venv_python = VENV_DIR / "bin" / "python"
    
    if not venv_python.exists():
        log_err("Venv python not found. Run setup first.")
        return

    cmd = [
        str(venv_python), "-m", "uvicorn", "main:app",
        "--host", str(cfg["api_host"]),
        "--port", str(cfg["api_port"]),
        "--reload",
    ]
    
    print(f"\n  {BOLD}{YELLOW}Server is starting at http://{cfg['api_host']}:{cfg['api_port']}{RESET}")
    print(f"  {YELLOW}Logs will appear below. Press Ctrl+C to stop.{RESET}\n")
    
    try:
        proc = subprocess.Popen(cmd, cwd=str(BACKEND_DIR))
        proc.wait()
    except KeyboardInterrupt:
        proc.send_signal(signal.SIGINT)
        proc.wait()
        print(f"\n{GREEN}Server stopped gracefully.{RESET}")

# ──────────────────── clean ────────────────────────────────────────

def clean(cfg: dict):
    print(f"\n{RED}{BOLD}── Cleanup Utility ──{RESET}")

    if VENV_DIR.exists():
        shutil.rmtree(VENV_DIR)
        log_ok(f"Removed virtual environment")

    if ENV_FILE.exists():
        ENV_FILE.unlink()
        log_ok(f"Removed .env file")

    answer = input(f"\n  Drop PostgreSQL database '{cfg['db_name']}' and user '{cfg['db_user']}'? [y/N]: ").strip().lower()
    if answer == "y":
        run(f"sudo -u postgres psql -c \"DROP DATABASE IF EXISTS {cfg['db_name']}\"", check=False)
        run(f"sudo -u postgres psql -c \"DROP ROLE IF EXISTS {cfg['db_user']}\"", check=False)
        log_ok("Database destroyed")

    print(f"\n{GREEN}Cleanup finished.{RESET}\n")

# ──────────────────── main ─────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Deployment and Management for The Daily Observer")
    parser.add_argument("--defaults", action="store_true",
                        help="Non-interactive setup using default values")
    parser.add_argument("--run", action="store_true",
                        help="Perform setup and start server immediately")
    parser.add_argument("--just-run", "-j", action="store_true",
                        help="Skip setup; just launch server (requires existing venv/.env)")
    parser.add_argument("--status", action="store_true",
                        help="Check health of required services")
    parser.add_argument("--clean", action="store_true",
                        help="Wipe local venv, config, and optionally DB")
    args = parser.parse_args()

    ensure_root()

    # Root sanity check
    if not BACKEND_DIR.is_dir():
        log_err(f"Backend directory not found at {BACKEND_DIR}")
        sys.exit(1)

    if args.status:
        check_status()
        return

    if args.just_run:
        cfg = load_config_from_env()
        run_server(cfg)
        return

    cfg = gather_config(use_defaults=args.defaults or args.clean)

    if args.clean:
        clean(cfg)
        return

    print(f"\n{BOLD}{CYAN}══════════════════════════════════════════════════════════════{RESET}")
    print(f"{BOLD}{CYAN}  DEPLOYMENT: THE DAILY OBSERVER{RESET}")
    print(f"{BOLD}{CYAN}══════════════════════════════════════════════════════════════{RESET}")

    install_system_packages()
    setup_postgres(cfg["db_name"], cfg["db_user"], cfg["db_pass"])
    setup_redis()
    setup_venv()
    write_env(cfg)

    print(f"\n{BOLD}{GREEN}══════════════════════════════════════════════════════════════{RESET}")
    print(f"{BOLD}{GREEN}  SETUP COMPLETE{RESET}")
    print(f"{BOLD}{GREEN}══════════════════════════════════════════════════════════════{RESET}")

    print(f"""
  {BOLD}Management Commands:{RESET}
  • Start Server  : sudo python3 deploy.py --just-run
  • Check Health  : sudo python3 deploy.py --status
  • Wipe / Reset  : sudo python3 deploy.py --clean
  
  {BOLD}Access Info:{RESET}
  • URL           : http://{cfg['api_host']}:{cfg['api_port']}
  • Frontend      : open frontend/index.html in your browser
  • Admin Credentials: {cfg['admin_user']} / {cfg['admin_pass']}
""")

    if args.run:
        run_server(cfg)


if __name__ == "__main__":
    main()
