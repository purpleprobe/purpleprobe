#!/usr/bin/env python3
"""One-command setup for PurpleProbe (Windows, macOS, Linux).

    python setup.py                  # backend venv + deps + .env secrets + frontend npm install
    python setup.py --skip-frontend  # backend only
    python setup.py --skip-backend   # frontend only
    python setup.py --env-only       # just generate purpleprobe_backend/.env (for Docker Compose)

Safe to re-run: an existing .env is never overwritten, only placeholder values are filled in.
Uses only the Python standard library.
"""
from __future__ import annotations

import argparse
import base64
import os
import re
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "purpleprobe_backend"
FRONTEND = ROOT / "purpleprobe_angular"
IS_WINDOWS = os.name == "nt"
MIN_PYTHON = (3, 12)

# Values in .env.example that must be replaced with generated secrets.
PLACEHOLDER_PREFIXES = ("GENERATE_", "CHANGE_THIS")


def step(msg: str) -> None:
    print(f"\n==> {msg}", flush=True)


def fail(msg: str) -> "None":
    print(f"\nERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def run(cmd: list[str], cwd: Path) -> None:
    print(f"    $ {' '.join(cmd)}", flush=True)
    try:
        subprocess.run(cmd, cwd=cwd, check=True)
    except subprocess.CalledProcessError as exc:
        fail(f"Command failed (exit {exc.returncode}): {' '.join(cmd)}")
    except FileNotFoundError:
        fail(f"Command not found: {cmd[0]}")


def venv_python() -> Path:
    return BACKEND / ".venv" / ("Scripts" if IS_WINDOWS else "bin") / ("python.exe" if IS_WINDOWS else "python")


def generated_values() -> dict[str, str]:
    return {
        "JWT_SECRET": secrets.token_urlsafe(48),
        # A Fernet key is 32 random bytes, url-safe base64 encoded.
        "ENCRYPTION_KEY": base64.urlsafe_b64encode(os.urandom(32)).decode("ascii"),
        "POSTGRES_PASSWORD": secrets.token_urlsafe(24),
    }


def prepare_env_file() -> None:
    env_path = BACKEND / ".env"
    example = BACKEND / ".env.example"

    if env_path.exists():
        text = env_path.read_text(encoding="utf-8")
        print("    .env already exists - keeping your values, filling in only placeholders.")
    elif example.exists():
        text = example.read_text(encoding="utf-8")
        print("    Creating .env from .env.example.")
    else:
        fail(f"{example} is missing. Restore it from the repository and re-run.")

    filled = []
    for key, value in generated_values().items():
        pattern = re.compile(rf"^({key}=)(.*)$", re.MULTILINE)
        match = pattern.search(text)
        if match is None:
            continue
        current = match.group(2).strip().strip("\"'")
        if current == "" or current.startswith(PLACEHOLDER_PREFIXES):
            text = pattern.sub(lambda m: m.group(1) + value, text, count=1)
            filled.append(key)

    env_path.write_text(text, encoding="utf-8")
    if filled:
        print(f"    Generated random values for: {', '.join(filled)}")
    else:
        print("    No placeholders left to fill.")
    print("    Keep .env private and back up ENCRYPTION_KEY (changing it makes stored LLM keys unreadable).")


def setup_backend() -> None:
    step("Backend: virtual environment")
    if not venv_python().exists():
        run([sys.executable, "-m", "venv", ".venv"], BACKEND)
    else:
        print("    .venv already exists.")

    step("Backend: installing Python dependencies")
    run([str(venv_python()), "-m", "pip", "install", "--upgrade", "pip"], BACKEND)
    run([str(venv_python()), "-m", "pip", "install", "-r", "requirements.txt"], BACKEND)

    step("Backend: configuring .env")
    prepare_env_file()

    step("Backend: verifying configuration")
    run([str(venv_python()), "-c", "from app.main import app; print('    Backend imports OK')"], BACKEND)


def setup_frontend() -> None:
    step("Frontend: installing npm dependencies")
    npm = shutil.which("npm")
    if npm is None:
        fail("npm not found. Install Node.js 20.19+, 22.12+ or 24+ from https://nodejs.org (or use --skip-frontend).")
    run([npm, "install"], FRONTEND)


def print_next_steps(backend: bool, frontend: bool) -> None:
    activate = r".venv\Scripts\activate" if IS_WINDOWS else "source .venv/bin/activate"
    print("\n" + "=" * 60)
    print("Setup complete. To start PurpleProbe:\n")
    if backend:
        print("  Terminal 1 (API):")
        print("    cd purpleprobe_backend")
        print(f"    {activate}")
        print("    uvicorn app.main:app --reload --port 8787\n")
    if frontend:
        print("  Terminal 2 (web UI):")
        print("    cd purpleprobe_angular")
        print("    npm start\n")
        print("  Then open http://localhost:4200 and use Sign up to create your organization.\n")
    if backend:
        print("  Real nmap/sqlmap runs need Docker (see README). Without it the rest of the app still works.")
        print("  Docker stack:  cd purpleprobe_backend && docker compose up -d --build")
    print("=" * 60)


def main() -> None:
    parser = argparse.ArgumentParser(description="Set up PurpleProbe for local development.")
    parser.add_argument("--skip-backend", action="store_true", help="do not set up the Python backend")
    parser.add_argument("--skip-frontend", action="store_true", help="do not install the Angular frontend")
    parser.add_argument("--env-only", action="store_true", help="only create/fill backend/.env (e.g. before `docker compose up`)")
    args = parser.parse_args()

    if sys.version_info < MIN_PYTHON:
        fail(f"Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+ is required (you have {sys.version.split()[0]}).")

    if args.env_only:
        step("Configuring backend .env")
        prepare_env_file()
        print("\nDone. Start the stack with:  cd purpleprobe_backend && docker compose up -d --build")
        return

    if not args.skip_backend:
        setup_backend()
    if not args.skip_frontend:
        setup_frontend()
    print_next_steps(not args.skip_backend, not args.skip_frontend)


if __name__ == "__main__":
    main()
