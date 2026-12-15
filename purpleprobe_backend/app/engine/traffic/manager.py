"""Starts/stops a real mitmproxy (`mitmdump`) subprocess per org that intercepts HTTP(S) traffic routed
through it and posts captured exchanges back to this API's existing traffic endpoints - the addon script
is app/engine/traffic/mitm_addon.py.

mitmproxy runs in its OWN virtualenv (Settings.mitm_venv_dir, default "<backend>/.venv-mitm"), never this
app's - mitmproxy's own dependency set pulls in a bcrypt/cryptography version that breaks this app's
passlib-based password hashing if installed into the same venv (discovered the hard way while building
this). Set it up once with:
    python -m venv .venv-mitm
    .venv-mitm\\Scripts\\pip install mitmproxy httpx   (.venv-mitm/bin/pip on macOS/Linux)

TLS interception needs mitmproxy's own CA trusted by whatever routes through the proxy - see
GET /api/traffic/proxy/ca-cert and the README for how to install it. State (CA cert, mitmproxy's own
config) lives per-org under Settings.mitm_confdir (default ~/.purpleprobe/mitm/<org_id>), kept entirely
separate from any other org's.
"""
import os
import shutil
import socket
import subprocess
from dataclasses import dataclass
from pathlib import Path

from app.core.config import get_settings
from app.core.security import create_token

settings = get_settings()
BACKEND_DIR = Path(__file__).resolve().parents[3]


@dataclass
class ProxyInfo:
    org_id: str
    port: int
    pid: int
    confdir: str


# In-memory only - a dev-scale proxy manager, not meant to survive an API restart (same spirit as
# app/engine/orchestrator.py's own in-process task tracking). Restarting the API stops any running proxy;
# the operator just starts it again from the UI.
_running: dict[str, tuple[subprocess.Popen, ProxyInfo]] = {}


class MitmNotAvailable(RuntimeError):
    """Raised when mitmdump can't be found in the configured/default mitm venv."""


def _venv_dir() -> Path:
    return Path(settings.mitm_venv_dir) if settings.mitm_venv_dir else BACKEND_DIR / ".venv-mitm"


def mitmdump_path() -> Path | None:
    venv = _venv_dir()
    candidate = venv / ("Scripts" if os.name == "nt" else "bin") / ("mitmdump.exe" if os.name == "nt" else "mitmdump")
    if candidate.exists():
        return candidate
    # Fall back to PATH, in case the operator installed it some other way.
    found = shutil.which("mitmdump")
    return Path(found) if found else None


def _confdir_for(org_id: str) -> Path:
    base = Path(settings.mitm_confdir) if settings.mitm_confdir else Path.home() / ".purpleprobe" / "mitm"
    confdir = base / org_id
    confdir.mkdir(parents=True, exist_ok=True)
    return confdir


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def status(org_id: str) -> ProxyInfo | None:
    entry = _running.get(org_id)
    if entry is None:
        return None
    proc, info = entry
    if proc.poll() is not None:  # the process exited on its own (crashed, killed externally, ...)
        _running.pop(org_id, None)
        return None
    return info


def start(org_id: str, user_id: str, port: int = 0) -> ProxyInfo:
    existing = status(org_id)
    if existing is not None:
        return existing

    mitmdump = mitmdump_path()
    if mitmdump is None:
        raise MitmNotAvailable(
            f"mitmdump not found in {_venv_dir()} or on PATH - set up the isolated venv first "
            "(see app/engine/traffic/manager.py docstring)."
        )

    confdir = _confdir_for(org_id)
    chosen_port = port or _free_port()
    token = create_token(user_id=user_id, org_id=org_id, token_type="access")
    addon_path = Path(__file__).with_name("mitm_addon.py")

    env = {
        **os.environ,
        "PP_API_BASE": settings.public_api_base_url,
        "PP_TOKEN": token,
        "PP_ORG_ID": org_id,
    }
    cmd = [
        str(mitmdump),
        "--listen-port", str(chosen_port),
        "--set", f"confdir={confdir}",
        "--set", "flow_detail=0",  # don't also dump flow summaries to stdout - the addon is the sink
        "-s", str(addon_path),
    ]
    proc = subprocess.Popen(cmd, cwd=str(confdir), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    info = ProxyInfo(org_id=org_id, port=chosen_port, pid=proc.pid, confdir=str(confdir))
    _running[org_id] = (proc, info)
    return info


def stop(org_id: str) -> bool:
    entry = _running.pop(org_id, None)
    if entry is None:
        return False
    proc, _info = entry
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
    return True


def ca_cert_path(org_id: str) -> Path | None:
    info = status(org_id)
    confdir = Path(info.confdir) if info else _confdir_for(org_id)
    cert = confdir / "mitmproxy-ca-cert.pem"
    return cert if cert.exists() else None
