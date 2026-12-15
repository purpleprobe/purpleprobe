from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_org, get_current_user, require_role
from app.core.tenancy import get_owned_or_404
from app.db.base import get_db
from app.db.models.tenancy import Organization, User
from app.db.models.traffic import TrafficEntry
from app.engine import guard
from app.engine.traffic import manager as proxy_manager
from app.engine.traffic.har import entries_to_har
from app.schemas.traffic import (
    ProxyStatusOut, TrafficCheckIn, TrafficCheckOut, TrafficEntryCreate, TrafficEntryDetailOut, TrafficEntryOut,
)
from app.services.mapping import traffic_entry_detail_out, traffic_entry_out

router = APIRouter(prefix="/traffic", tags=["traffic"])

# MED-05 fix: Allowlist for HTTP methods
ALLOWED_HTTP_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS", "CONNECT", "TRACE", "all"}


@router.get("", response_model=list[TrafficEntryOut])
async def list_traffic(
    task_id: str | None = None, method: str | None = None, limit: int = 200,
    org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> list[TrafficEntryOut]:
    # MED-05 fix: Validate method against allowlist
    if method and method not in ALLOWED_HTTP_METHODS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid method. Must be one of: {', '.join(sorted(ALLOWED_HTTP_METHODS))}"
        )

    # MED-05 fix: Validate limit is reasonable
    if limit < 1 or limit > 1000:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Limit must be between 1 and 1000"
        )

    stmt = select(TrafficEntry).where(TrafficEntry.org_id == org.id)
    if task_id:
        stmt = stmt.where(TrafficEntry.task_id == task_id)
    if method and method != "all":
        stmt = stmt.where(TrafficEntry.method == method)
    stmt = stmt.order_by(TrafficEntry.created_at.desc()).limit(limit)
    rows = (await db.execute(stmt)).scalars().all()
    return [traffic_entry_out(r) for r in reversed(rows)]


@router.get("/har", response_model=None)
async def export_har(
    task_id: str | None = None, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> dict:
    stmt = select(TrafficEntry).where(TrafficEntry.org_id == org.id)
    if task_id:
        stmt = stmt.where(TrafficEntry.task_id == task_id)
    rows = (await db.execute(stmt.order_by(TrafficEntry.created_at.asc()))).scalars().all()
    return entries_to_har(rows)


@router.get("/proxy/status", response_model=ProxyStatusOut)
async def proxy_status(org: Organization = Depends(get_current_org)) -> ProxyStatusOut:
    info = proxy_manager.status(org.id)
    return ProxyStatusOut(
        running=info is not None, port=info.port if info else None, pid=info.pid if info else None,
        ca_cert_available=proxy_manager.ca_cert_path(org.id) is not None,
    )


@router.post("/proxy/start", response_model=ProxyStatusOut, dependencies=[Depends(require_role("admin"))])
async def start_proxy(
    org: Organization = Depends(get_current_org), user: User = Depends(get_current_user),
) -> ProxyStatusOut:
    """Starts a real mitmproxy process for this org (app/engine/traffic/manager.py) - a live network proxy
    bound to a local port, not an on-demand CLI tool, so this is admin/owner-gated."""
    try:
        info = proxy_manager.start(org.id, user.id)
    except proxy_manager.MitmNotAvailable as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    return ProxyStatusOut(running=True, port=info.port, pid=info.pid, ca_cert_available=proxy_manager.ca_cert_path(org.id) is not None)


@router.post("/proxy/stop", response_model=ProxyStatusOut, dependencies=[Depends(require_role("admin"))])
async def stop_proxy(org: Organization = Depends(get_current_org)) -> ProxyStatusOut:
    proxy_manager.stop(org.id)
    return ProxyStatusOut(running=False, ca_cert_available=proxy_manager.ca_cert_path(org.id) is not None)


@router.get("/proxy/ca-cert")
async def download_ca_cert(org: Organization = Depends(get_current_org)):
    """The CA cert the operator must install/trust to intercept HTTPS through the proxy - see the README
    for what trusting this actually means before installing it anywhere."""
    cert = proxy_manager.ca_cert_path(org.id)
    if cert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No CA certificate yet - start the proxy at least once first.")
    return FileResponse(cert, media_type="application/x-pem-file", filename="purpleprobe-mitm-ca-cert.pem")


@router.post("/check", response_model=TrafficCheckOut)
async def check_traffic(
    payload: TrafficCheckIn, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> TrafficCheckOut:
    """Real-time pre-forward guard check called by the mitmproxy addon (app/engine/traffic/mitm_addon.py)
    before a request reaches the target, and again before a response reaches the client - a "deny" here
    becomes a live block, not just a flag after the fact."""
    if payload.stage not in ("input", "output"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="stage must be 'input' or 'output'")
    result = await guard.evaluate(db, org.id, payload.stage, payload.text)
    return TrafficCheckOut(policy=result.policy, rule_name=result.rule.name if result.rule else None)


@router.get("/{entry_id}", response_model=TrafficEntryDetailOut)
async def get_traffic_detail(
    entry_id: str, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> TrafficEntryDetailOut:
    entry = await get_owned_or_404(db, TrafficEntry, entry_id, org.id)
    return traffic_entry_detail_out(entry)


@router.post("", response_model=TrafficEntryOut, status_code=201)
async def ingest_traffic(
    payload: TrafficEntryCreate, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> TrafficEntryOut:
    """Used by the real mitmproxy addon (app/engine/traffic/mitm_addon.py, started via
    app/engine/traffic/manager.py) or the engine itself when a worker agent makes an HTTP request as part
    of a task. Independently re-checks the response content against the org's output-targeted intercept
    rules and flags the entry if it matches - the addon already did a live pre-forward check, but this
    makes flagging consistent no matter what posts here."""
    data = payload.model_dump()
    response_text = "\n".join(f"{k}: {v}" for k, v in (data.get("response_headers") or {}).items()) + "\n\n" + (data.get("response_body") or "")
    if response_text.strip():
        result = await guard.evaluate(db, org.id, "output", response_text)
        if result.policy in ("ask", "deny"):
            data["flagged"] = True

    entry = TrafficEntry(org_id=org.id, **data)
    db.add(entry)
    await db.commit()
    await db.refresh(entry)
    return traffic_entry_out(entry)
