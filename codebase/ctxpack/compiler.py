from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, cast

import yaml

from ctxpack.contracts.errors import ContextTooLargeError
from ctxpack.contracts.models import Config, SchemaCtx, SessionContext, TokenBudgetConfig

try:
    import tiktoken
    _HAS_TIKTOKEN = True
except ImportError:
    _HAS_TIKTOKEN = False

_ENCODING = "cl100k_base"


def count_tokens(text: str) -> int:
    if _HAS_TIKTOKEN:
        enc = tiktoken.get_encoding(_ENCODING)
        return len(enc.encode(text))
    return max(1, len(text) // 4)


@dataclass
class Section:
    name: str
    content: str
    tokens: int = 0
    priority: int = 9

    def __post_init__(self) -> None:
        if self.tokens == 0 and self.content:
            self.tokens = count_tokens(self.content)


@dataclass
class CompiledContext:
    sections_kept: list[Section] = field(default_factory=list)
    sections_dropped: list[Section] = field(default_factory=list)
    total_tokens: int = 0
    budget: int = 0


def make_sections(
    schema: SchemaCtx,
    session: SessionContext,
    config: TokenBudgetConfig | None = None,
) -> list[Section]:
    sections: list[Section] = []

    sections.append(Section(
        name="identity",
        content=(
            f"project: {schema.project.name} | "
            f"domain: {schema.project.domain} | "
            f"lang: {', '.join(schema.project.lang)}"
        ),
        priority=1,
    ))

    constraints_text = ""
    if schema.constraints.never:
        constraints_text += "never: " + ", ".join(schema.constraints.never) + "\n"
    if schema.constraints.always:
        constraints_text += "always: " + ", ".join(schema.constraints.always)
    if constraints_text:
        sections.append(Section(
            name="constraints",
            content=constraints_text.strip(),
            priority=2,
        ))

    task = schema.active_context.task or session.task or ""
    if task:
        if count_tokens(task) > 200:
            if _HAS_TIKTOKEN:
                enc = tiktoken.get_encoding(_ENCODING)
                tokens = enc.encode(task)
                task = enc.decode(tokens[:200]) + "..."
            else:
                task = task[:800] + "..."
        sections.append(Section(
            name="task",
            content=task,
            priority=3,
        ))

    known_issues = session.known_issues or schema.known_issues
    if known_issues:
        sections.append(Section(
            name="known_issues",
            content="\n".join(known_issues),
            priority=4,
        ))

    active_files = session.active_files or schema.active_context.files
    if active_files:
        sections.append(Section(
            name="active_files",
            content="\n".join(active_files),
            priority=5,
        ))

    notes = session.notes or schema.notes
    if notes:
        sections.append(Section(
            name="notes",
            content="\n".join(notes),
            priority=6,
        ))

    if session.git_summary:
        sections.append(Section(
            name="git_summary",
            content=session.git_summary,
            priority=7,
        ))

    if schema.conventions.naming or schema.conventions.units or schema.conventions.patterns:
        conv_parts: list[str] = []
        if schema.conventions.naming:
            conv_parts.append(f"naming: {schema.conventions.naming}")
        if schema.conventions.units:
            conv_parts.append(f"units: {schema.conventions.units}")
        if schema.conventions.patterns:
            conv_parts.append(f"patterns: {', '.join(schema.conventions.patterns)}")
        sections.append(Section(
            name="conventions",
            content=" | ".join(conv_parts),
            priority=8,
        ))

    if session.shell_cmds:
        sections.append(Section(
            name="shell_cmds",
            content="\n".join(session.shell_cmds),
            priority=9,
        ))

    return sections


def compile(
    schema: SchemaCtx,
    session: SessionContext,
    config: Config | None = None,
    budget: int | None = None,
) -> CompiledContext:
    budget_config = config.token_budget if config else TokenBudgetConfig()
    effective_budget = budget if budget is not None else budget_config.reserved

    sections = make_sections(schema, session, budget_config)
    sections.sort(key=lambda s: s.priority)

    kept: list[Section] = []
    dropped: list[Section] = []
    total = 0

    for section in sections:
        if total + section.tokens <= effective_budget:
            kept.append(section)
            total += section.tokens
        elif section.priority <= 3:
            kept.append(section)
            total += section.tokens
            if total > budget_config.hard_limit:
                raise ContextTooLargeError(total, budget_config.hard_limit)
        else:
            dropped.append(section)

    return CompiledContext(
        sections_kept=kept,
        sections_dropped=dropped,
        total_tokens=total,
        budget=effective_budget,
    )


def emit_yaml(ctx: CompiledContext) -> str:
    data: dict[str, Any] = {"ctxpack_context": {}}
    for section in ctx.sections_kept:
        data["ctxpack_context"][section.name] = section.content
    data["_token_info"] = {
        "total_tokens": ctx.total_tokens,
        "budget": ctx.budget,
        "sections_kept": len(ctx.sections_kept),
        "sections_dropped": len(ctx.sections_dropped),
    }
    return cast(str, yaml.dump(data, default_flow_style=False, sort_keys=False))


def emit_system_prompt(ctx: CompiledContext) -> str:
    lines: list[str] = [f"# Project context [ctxpack] — {ctx.total_tokens}/{ctx.budget} tok"]
    for section in ctx.sections_kept:
        lines.append(f"# {section.name}: {section.content}")
    return "\n".join(lines)


def emit_mcp_response(ctx: CompiledContext) -> dict[str, Any]:
    return {
        "context": {s.name: s.content for s in ctx.sections_kept},
        "token_count": ctx.total_tokens,
        "budget": ctx.budget,
        "sections_kept": len(ctx.sections_kept),
        "sections_dropped": [s.name for s in ctx.sections_dropped],
    }
