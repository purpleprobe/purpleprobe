from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_org
from app.core.tenancy import get_owned_or_404
from app.db.base import get_db
from app.db.models.tasks import SEVERITIES, Finding, FindingCase, FindingRetest, Task
from app.db.models.tenancy import Organization
from app.engine import guard
from app.engine.orchestrator import retest_finding, suggest_duplicate_findings
from app.schemas.tasks import (
    FindingCaseMergeIn, FindingCaseOut, FindingCaseSuggestion, FindingOut, FindingRetestOut, FindingStatusUpdate,
    ReportOut,
)
from app.services.mapping import finding_case_out, finding_out, finding_retest_out, report_out
from app.services.reports import case_report_markdown

router = APIRouter(prefix="/findings", tags=["findings"])


@router.get("", response_model=list[FindingOut])
async def list_findings(
    task_id: str | None = None, severity: str | None = None,
    org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> list[FindingOut]:
    # MED-05 fix: Validate severity against allowlist
    if severity and severity != "all" and severity not in SEVERITIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid severity. Must be one of: {', '.join(SEVERITIES)} or 'all'"
        )

    stmt = select(Finding, Task.code).join(Task, Task.id == Finding.task_id).where(Finding.org_id == org.id)
    if task_id:
        stmt = stmt.where(Finding.task_id == task_id)
    if severity and severity != "all":
        stmt = stmt.where(Finding.severity == severity)
    rows = (await db.execute(stmt.order_by(Finding.created_at.desc()))).all()
    return [finding_out(f, task_code=code) for f, code in rows]


@router.get("/cases", response_model=list[FindingCaseOut])
async def list_finding_cases(org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> list[FindingCaseOut]:
    cases = (await db.execute(select(FindingCase).where(FindingCase.org_id == org.id).order_by(FindingCase.created_at.desc()))).scalars().all()
    out = []
    for case in cases:
        members = (await db.execute(select(Finding).where(Finding.case_id == case.id))).scalars().all()
        out.append(finding_case_out(case, members=members))
    return out


@router.get("/cases/{case_id}", response_model=FindingCaseOut)
async def get_finding_case(case_id: str, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> FindingCaseOut:
    case = await get_owned_or_404(db, FindingCase, case_id, org.id)
    members = (await db.execute(select(Finding).where(Finding.case_id == case.id))).scalars().all()
    return finding_case_out(case, members=members)


@router.get("/cases/{case_id}/report", response_model=ReportOut)
async def get_finding_case_report(case_id: str, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> ReportOut:
    case = await get_owned_or_404(db, FindingCase, case_id, org.id)
    members = (await db.execute(select(Finding).where(Finding.case_id == case.id))).scalars().all()
    return report_out(case_report_markdown(case, members=members))


@router.get("/duplicates/suggest", response_model=list[FindingCaseSuggestion])
async def suggest_duplicates(
    task_id: str, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> list[FindingCaseSuggestion]:
    """LLM-suggested candidate duplicate groups for one task's un-cased findings - purely advisory, never
    merges anything itself. Empty (not an error) when there's no LLM profile configured or fewer than 2
    un-cased findings; the operator reviews and confirms via POST /findings/cases."""
    await get_owned_or_404(db, Task, task_id, org.id)
    suggestions = await suggest_duplicate_findings(db, task_id, org.id)
    return [FindingCaseSuggestion(finding_ids=s["finding_ids"], reason=s["reason"]) for s in suggestions]


@router.post("/cases", response_model=FindingCaseOut, status_code=201)
async def merge_findings(
    payload: FindingCaseMergeIn, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> FindingCaseOut:
    """Operator-confirmed merge into a case (see suggest_duplicates for candidates) - the scoped-down,
    human-approved version of ARTEX's autonomous finding-merge workflow (agent/finding_cases.go)."""
    rows = (
        await db.execute(select(Finding).where(Finding.id.in_(payload.finding_ids), Finding.org_id == org.id))
    ).scalars().all()
    if len(rows) != len(set(payload.finding_ids)):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="One or more findings were not found")
    task_ids = {f.task_id for f in rows}
    if len(task_ids) > 1:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only findings from the same task can be merged into one case")

    case = FindingCase(org_id=org.id, title=payload.title, summary=payload.summary, status="open")
    db.add(case)
    await db.flush()
    for f in rows:
        f.case_id = case.id
    await db.commit()
    await db.refresh(case)
    return finding_case_out(case, members=rows)


@router.delete("/{finding_id}/case", response_model=FindingOut)
async def remove_finding_from_case(
    finding_id: str, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> FindingOut:
    finding = await get_owned_or_404(db, Finding, finding_id, org.id)
    finding.case_id = None
    await db.commit()
    await db.refresh(finding)
    task = await db.get(Task, finding.task_id)
    return finding_out(finding, task_code=task.code)


@router.patch("/{finding_id}/status", response_model=FindingOut)
async def update_finding_status(
    finding_id: str, payload: FindingStatusUpdate,
    org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> FindingOut:
    finding = await get_owned_or_404(db, Finding, finding_id, org.id)
    finding.status = payload.status
    await db.commit()
    await db.refresh(finding)
    task = await db.get(Task, finding.task_id)
    return finding_out(finding, task_code=task.code)


@router.get("/{finding_id}/retests", response_model=list[FindingRetestOut])
async def list_finding_retests(
    finding_id: str, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> list[FindingRetestOut]:
    await get_owned_or_404(db, Finding, finding_id, org.id)
    rows = (await db.execute(select(FindingRetest).where(FindingRetest.finding_id == finding_id).order_by(FindingRetest.created_at.desc()))).scalars().all()
    return [finding_retest_out(r) for r in rows]


@router.post("/{finding_id}/retest", response_model=FindingRetestOut, status_code=201)
async def create_finding_retest(
    finding_id: str, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> FindingRetestOut:
    """Re-runs the finding's original check for real and records a reproduced/fixed/inconclusive verdict
    (app/engine/orchestrator.py retest_finding) - a fixed verdict auto-flips the finding's status.
    A standalone retest isn't part of a task tick, so unlike a task action a guard "ask" verdict here
    can't be auto-resumed via the Approvals page - it fails closed with a 409 instead; adjust the matching
    intercept rule if this check should be allowed to re-run on demand."""
    finding = await get_owned_or_404(db, Finding, finding_id, org.id)
    if finding.source_tool not in ("sqlmap", "http_probe"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This finding has no recorded source check to retest (it predates Phase 2, or wasn't tool-produced).")

    command = finding.source_command or ""
    decision = await guard.evaluate(db, org.id, "command", command)
    if decision.policy == "deny":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Blocked by guard rule \"{decision.rule.name}\"." if decision.rule else "Blocked by a guard rule.")
    if decision.policy == "ask":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"This re-run needs operator approval under the \"{decision.rule.name}\" rule, which a standalone retest can't request automatically - adjust the rule if this check should be allowed on demand." if decision.rule else "This re-run needs operator approval, which a standalone retest can't request automatically.",
        )

    try:
        retest = await retest_finding(db, finding, org.id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return finding_retest_out(retest)
