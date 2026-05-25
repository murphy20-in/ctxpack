from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path

import yaml

from ctxpack.compiler import compile as compile_context
from ctxpack.compiler import emit_mcp_response, emit_yaml
from ctxpack.config import load_config
from ctxpack.contracts.constants import (
    HANDOFF_FILENAME,
    LAST_HANDOFF_FILENAME,
)
from ctxpack.contracts.models import SchemaCtx, SessionContext, SessionCtx
from ctxpack.contracts.results import HandoffResult


def generate_handoff(
    repo_root: Path,
    agent: str = "generic",
) -> HandoffResult:
    schema_path = repo_root / ".ctx" / "schema.ctx.yaml"
    session_path = repo_root / ".ctx" / "session.yaml"
    notes_path = repo_root / ".ctx" / ".session_notes"
    config = load_config(repo_root / ".ctx" / "config.yaml")

    if not schema_path.exists():
        return HandoffResult(
            ok=False,
            errors=["schema.ctx.yaml not found. Run 'ctxpack init' first."],
        )

    schema = SchemaCtx(**yaml.safe_load(schema_path.read_text()))

    session = None
    if session_path.exists():
        raw = yaml.safe_load(session_path.read_text())
        if isinstance(raw, dict) and isinstance(raw.get("saved_at"), str):
            raw["saved_at"] = datetime.fromisoformat(raw["saved_at"])
        session = SessionCtx(**raw)

    notes: list[str] = []
    if notes_path.exists():
        notes = [
            ln.strip() for ln in notes_path.read_text().split("\n") if ln.strip()
        ]

    session_ctx = SessionContext(notes=notes)
    if session and session.context:
        session_ctx = session.context

    compiled = compile_context(schema, session_ctx, config)

    context_yaml = emit_yaml(compiled)
    context_mcp = emit_mcp_response(compiled)
    context_hash = hashlib.sha256(context_yaml.encode()).hexdigest()

    timestamp = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    handoff_md = _render_handoff_markdown(
        project_name=schema.project.name,
        project_domain=schema.project.domain,
        project_langs=", ".join(schema.project.lang),
        repo_path=str(repo_root),
        timestamp=timestamp,
        agent=agent,
        budget=compiled.budget,
        token_count=compiled.total_tokens,
        sections_kept=len(compiled.sections_kept),
        sections_dropped=len(compiled.sections_dropped),
        context_hash=context_hash,
        context_yaml=context_yaml,
        context_mcp=context_mcp,
        task=schema.active_context.task or (session_ctx.task or "none"),
    )

    handoff_hash = hashlib.sha256(handoff_md.encode()).hexdigest()

    handoff_path = repo_root / ".ctx" / HANDOFF_FILENAME
    handoff_path.write_text(handoff_md)

    state_path = repo_root / ".ctx" / LAST_HANDOFF_FILENAME
    state_data = {
        "timestamp": timestamp,
        "agent": agent,
        "context_hash": context_hash,
        "handoff_hash": handoff_hash,
        "token_count": compiled.total_tokens,
        "budget": compiled.budget,
        "sections_kept": len(compiled.sections_kept),
        "sections_dropped": len(compiled.sections_dropped),
    }
    state_path.write_text(
        yaml.dump(state_data, default_flow_style=False, sort_keys=False),
    )

    return HandoffResult(
        ok=True,
        path=handoff_path,
        state_path=state_path,
        agent=agent,
        context_hash=context_hash,
        handoff_hash=handoff_hash,
        token_count=compiled.total_tokens,
        budget=compiled.budget,
        sections_kept=len(compiled.sections_kept),
        sections_dropped=len(compiled.sections_dropped),
    )


def check_handoff(repo_root: Path) -> HandoffResult:
    handoff_path = repo_root / ".ctx" / HANDOFF_FILENAME
    state_path = repo_root / ".ctx" / LAST_HANDOFF_FILENAME

    if not handoff_path.exists():
        return HandoffResult(
            ok=False,
            errors=["No handoff file found. Run 'ctxpack handoff' first."],
        )

    if not state_path.exists():
        return HandoffResult(
            ok=False,
            errors=["No handoff state found. Run 'ctxpack handoff' first."],
        )

    try:
        current_content = handoff_path.read_text()
        current_hash = hashlib.sha256(current_content.encode()).hexdigest()
        state = yaml.safe_load(state_path.read_text())
        stored_hash = state.get("handoff_hash", "")

        if current_hash != stored_hash:
            return HandoffResult(
                ok=False,
                errors=[
                    f"Handoff file has been modified. "
                    f"Stored hash: {stored_hash[:16]}..., "
                    f"Current hash: {current_hash[:16]}...",
                ],
                context_hash=state.get("context_hash", ""),
                handoff_hash=current_hash,
                token_count=state.get("token_count", 0),
                budget=state.get("budget", 0),
            )

        return HandoffResult(
            ok=True,
            path=handoff_path,
            state_path=state_path,
            agent=state.get("agent", "generic"),
            context_hash=state.get("context_hash", ""),
            handoff_hash=stored_hash,
            token_count=state.get("token_count", 0),
            budget=state.get("budget", 0),
            sections_kept=state.get("sections_kept", 0),
            sections_dropped=state.get("sections_dropped", 0),
        )
    except (OSError, yaml.YAMLError, KeyError) as e:
        return HandoffResult(
            ok=False,
            errors=[f"Handoff integrity check failed: {e}"],
        )


def _render_handoff_markdown(
    project_name: str,
    project_domain: str,
    project_langs: str,
    repo_path: str,
    timestamp: str,
    agent: str,
    budget: int,
    token_count: int,
    sections_kept: int,
    sections_dropped: int,
    context_hash: str,
    context_yaml: str,
    context_mcp: dict[str, object],
    task: str,
) -> str:
    lines: list[str] = [
        f"# ctxpack Handoff — {project_name}",
        "",
        "## Receipt",
        "",
        "```text",
        f"ctxpack receipt: {context_hash[:12]} | project={project_name}",
        "```",
        "",
        "## Metadata",
        "",
        "| Field | Value |",
        "|-------|-------|",
        f"| Project | {project_name} |",
        f"| Domain | {project_domain} |",
        f"| Languages | {project_langs} |",
        f"| Repository | {repo_path} |",
        f"| Generated | {timestamp} |",
        f"| Target agent | {agent} |",
        f"| Token budget | {budget} |",
        f"| Context hash | {context_hash[:16]}... |",
        "",
        "## Session Status",
        "",
        "| Metric | Value |",
        "|--------|-------|",
        f"| Active task | {task} |",
        f"| Sections kept | {sections_kept} |",
        f"| Sections dropped | {sections_dropped} |",
        f"| Token usage | {token_count}/{budget} |",
        "",
        "## Compiled Context (YAML)",
        "",
        "```yaml",
        context_yaml.strip(),
        "```",
        "",
        "## Context (MCP JSON)",
        "",
        "```json",
        str(context_mcp).strip(),
        "```",
        "",
        "## Verification Instructions",
        "",
        "1. To verify this handoff has not been tampered with:",
        "   ```bash",
        "   ctxpack handoff --check",
        "   ```",
        "2. The AI session MUST cite the receipt in its first response:",
        "   ```text",
        f"   ctxpack receipt: {context_hash[:12]} | project={project_name}",
        "   ```",
        "3. If the AI cannot cite this receipt, the handoff was not consumed.",
        "",
        "## Integrity",
        "",
        f"- SHA-256 (context payload): `{context_hash}`",
        f"- SHA-256 (this file): `{hashlib.sha256(b'').hexdigest()}`",
        "",
    ]

    full = "\n".join(lines)
    file_hash = hashlib.sha256(full.encode()).hexdigest()

    lines[-2] = f"- SHA-256 (this file): `{file_hash}`"

    return "\n".join(lines)
