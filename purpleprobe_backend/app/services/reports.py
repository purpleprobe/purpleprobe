"""Markdown report generation for a task or a finding case (Phase 2's scoped-down version of ARTEX's
finding_report.go/finding_case_reviews.go - a straightforward, deterministic export, not an LLM-authored
document). Kept framework-free (plain string building) since this is the one call site.
"""
from datetime import datetime, timezone

from app.db.models.tasks import DiscoverItem, Finding, FindingCase, Goal, Task


def _fmt_time(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M UTC")


def _sort_key(f: Finding) -> datetime:
    """SQLite returns naive datetimes for DateTime(timezone=True) columns, but a Finding just added (and
    not yet reloaded) in the same session still carries the aware value it was created with - sorting a
    mix of the two raises TypeError, so normalise to naive before comparing."""
    dt = f.created_at
    return dt.replace(tzinfo=None) if dt.tzinfo is not None else dt


def task_report_markdown(
    task: Task, *, findings: list[Finding], goals: list[Goal], discover_items: list[DiscoverItem],
) -> str:
    lines = [
        f"# {task.title}",
        "",
        f"- **Task code:** `{task.code}`",
        f"- **Target:** `{task.target}`",
        f"- **Status:** {task.status}",
        f"- **Generated:** {_fmt_time(datetime.now(timezone.utc))}",
        "",
        "## Goal",
        "",
        task.goal,
        "",
    ]

    if goals:
        lines += ["## Sub-goals", ""]
        for g in goals:
            box = "[x]" if g.status == "met" else "[ ]"
            lines.append(f"- {box} {g.text}")
            if g.criterion:
                lines.append(f"  - Criterion: {g.criterion}")
            if g.status == "met" and g.evidence:
                lines.append(f"  - Evidence: {g.evidence}")
        lines.append("")

    lines += ["## Findings", ""]
    if findings:
        for f in sorted(findings, key=_sort_key):
            lines += [
                f"### [{f.severity.upper()}] {f.name}",
                "",
                f"- **Asset:** `{f.asset}`",
                f"- **Type:** {f.type}",
                f"- **Status:** {f.status}",
                f"- **Evidence items:** {f.evidence_count}",
                "",
                f.summary,
                "",
            ]
    else:
        lines += ["_No findings recorded for this task._", ""]

    if discover_items:
        lines += ["## Discovery log", ""]
        for i in discover_items:
            lines.append(f"- **[{i.type}]** {i.title} - {i.detail}")
        lines.append("")

    return "\n".join(lines)


def case_report_markdown(case: FindingCase, *, members: list[Finding]) -> str:
    lines = [
        f"# Finding case: {case.title}",
        "",
        f"- **Status:** {case.status}",
        f"- **Members:** {len(members)}",
        f"- **Generated:** {_fmt_time(datetime.now(timezone.utc))}",
        "",
    ]
    if case.summary:
        lines += ["## Unified summary", "", case.summary, ""]

    lines += ["## Member findings", ""]
    for f in sorted(members, key=_sort_key):
        lines += [
            f"### [{f.severity.upper()}] {f.name}",
            "",
            f"- **Asset:** `{f.asset}`",
            f"- **Type:** {f.type}",
            f"- **Status:** {f.status}",
            "",
            f.summary,
            "",
        ]
    return "\n".join(lines)

