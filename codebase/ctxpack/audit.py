from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ctxpack.compiler import compile as compile_context
from ctxpack.contracts.models import Config, SchemaCtx
from ctxpack.contracts.results import AuditResult, DriftWarning


def audit(
    schema: SchemaCtx,
    session: object | None = None,
    config: Config | None = None,
    repo_root: Path | None = None,
) -> AuditResult:
    from ctxpack.contracts.models import SessionContext

    session_ctx = SessionContext()
    if session is not None:
        s = getattr(session, "context", None)
        if s is not None:
            session_ctx = s

    config = config or Config()
    compiled = compile_context(schema, session_ctx, config)

    sections_list: list[dict[str, Any]] = []
    for section in compiled.sections_kept:
        sections_list.append({
            "name": section.name,
            "tokens": section.tokens,
            "priority": section.priority,
            "status": "kept",
        })
    for section in compiled.sections_dropped:
        sections_list.append({
            "name": section.name,
            "tokens": section.tokens,
            "priority": section.priority,
            "status": "dropped",
        })

    drift_warnings: list[DriftWarning] = []

    if repo_root is not None:
        for f in session_ctx.active_files:
            fp = repo_root / f
            if not fp.exists():
                drift_warnings.append(
                    DriftWarning(type="stale_file", message=f"File not found: {f}", file=fp)
                )

    if repo_root is not None:
        schema_path = repo_root / ".ctx" / "schema.ctx.yaml"
        if schema_path.exists():
            mtime = datetime.fromtimestamp(schema_path.stat().st_mtime, tz=UTC)
            age = datetime.now(UTC) - mtime
            if age.days > 7:
                drift_warnings.append(
                    DriftWarning(type="stale_schema", message="Schema not modified in 7+ days")
                )

    return AuditResult(
        ok=True,
        sections=sections_list,
        total_tokens=compiled.total_tokens,
        drift_warnings=drift_warnings,
    )
