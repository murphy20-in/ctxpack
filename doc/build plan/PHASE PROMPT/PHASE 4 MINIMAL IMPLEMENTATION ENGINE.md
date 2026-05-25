# PHASE 4 — MINIMAL IMPLEMENTATION ENGINE

## Overview

**Mode:** IMPLEMENT
**Purpose:** Implement ONLY the core of ctxpack: schema loading, config loading, compiler core, token counting, and deterministic emitters. No watcher, no MCP, no verifier, no shell installers. This is the smallest possible implementation that satisfies the contracts and passes the tests.
**Input:** TEST MATRIX DIGEST (paste from Phase 3 output)
**Output:** IMPLEMENTATION DIGEST (under 200 tokens)

---

## System Prompt

```
[MASTER SYSTEM PROMPT — paste from MASTER_SYSTEM_PROMPT.md]
[TEST MATRIX DIGEST — paste the TEST MATRIX DIGEST block from Phase 3 output]

CURRENT MODE: IMPLEMENT

You are operating in IMPLEMENT mode in the Minimal Implementation Engine phase.
You may ONLY implement: schema loading, config loading, compiler core, token counting, deterministic emitters.
You may NOT implement: watcher, MCP, verifier, shell installers, history, session manager.
```

---

## GOAL

Implement the minimal viable core of ctxpack that passes all Phase 3 tests. Every function must be typed, deterministic, and satisfy the contracts defined in Phase 2. The compiler must remain pure (zero I/O). The diff must be as small as possible.

---

## DELIVERABLES

### 1. ctxpack/__init__.py
```python
"""ctxpack — universal session-context manager for LLM-assisted development."""

__version__ = "0.1.0"
```

### 2. ctxpack/models/__init__.py
```python
from ctxpack.models.schema import SchemaCtx, ProjectConfig, Conventions, Constraints, ActiveContext
from ctxpack.models.session import SessionCtx, SessionContext

__all__ = [
    "SchemaCtx", "ProjectConfig", "Conventions", "Constraints", "ActiveContext",
    "SessionCtx", "SessionContext",
]
```

### 3. ctxpack/models/schema.py
Full implementation of all SchemaCtx Pydantic models as defined in Phase 2 contracts.

### 4. ctxpack/models/session.py
Full implementation of all SessionCtx Pydantic models as defined in Phase 2 contracts.

### 5. ctxpack/config.py — Configuration Loading
```python
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field


class Config(BaseModel):
    """ctxpack configuration from .ctx/config.yaml."""
    token_budget: "TokenBudgetConfig" = Field(default_factory=lambda: TokenBudgetConfig())
    session: "SessionConfig" = Field(default_factory=lambda: SessionConfig())
    watcher: "WatcherConfig" = Field(default_factory=lambda: WatcherConfig())


class TokenBudgetConfig(BaseModel):
    reserved: int = 800
    warn_at: int = 700
    hard_limit: int = 900
    model: str = "claude-sonnet-4-6"


class SessionConfig(BaseModel):
    auto_confirm: bool = False
    verify_timeout_seconds: int = 300
    history_keep_days: int = 30


class WatcherConfig(BaseModel):
    idle_minutes: int = 30


def load_config(path: Path) -> Config:
    """Load config from YAML file, falling back to defaults on any error."""
    if not path.exists():
        return Config()
    import yaml
    with open(path) as f:
        data = yaml.safe_load(f)
    if data is None:
        return Config()
    return Config(**data)


def default_config() -> Config:
    return Config()
```

### 6. ctxpack/compiler.py — Core Compiler

This is the most critical file. It must be pure — no I/O, no side effects.

```python
import tiktoken
from typing import Optional
from ctxpack.models.schema import SchemaCtx
from ctxpack.models.session import SessionCtx
from ctxpack.config import Config
from ctxpack.contracts.errors import ContextTooLargeError
from ctxpack.contracts.results import CompileResult


_enc = tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str) -> int:
    """Count tokens in a string using cl100k_base encoding."""
    if not text:
        return 0
    return len(_enc.encode(text))


class Section:
    """A section of compiled context with priority and token count."""
    name: str
    content: str
    tokens: int
    priority: int  # 1 = never drop, 9 = drop first

    def __init__(self, name: str, content: str, priority: int):
        self.name = name
        self.content = content
        self.tokens = count_tokens(content)
        self.priority = priority


class CompiledContext:
    """Result of context compilation with sections kept and dropped."""
    sections_kept: list[Section]
    sections_dropped: list[Section]
    total_tokens: int
    budget: int

    def __init__(self, sections_kept: list[Section], sections_dropped: list[Section], budget: int):
        self.sections_kept = sections_kept
        self.sections_dropped = sections_dropped
        self.total_tokens = sum(s.tokens for s in sections_kept)
        self.budget = budget


def make_sections(schema: SchemaCtx, session: SessionCtx, config: Config) -> list[Section]:
    """Build all sections from schema + session, preserving field priority."""
    sections = []

    # Priority 1: Identity — NEVER DROP
    project = schema.project
    identity = (
        f"name: {project.name}\n"
        f"domain: {project.domain}\n"
        f"lang: {'+'.join(project.lang)}\n"
    )
    if project.entry_point:
        identity += f"entry: {project.entry_point}\n"
    sections.append(Section("identity", identity, 1))

    # Priority 2: Constraints — NEVER DROP
    if schema.constraints:
        constraints_text = ""
        if schema.constraints.never:
            constraints_text += f"never: {'; '.join(schema.constraints.never)}\n"
        if schema.constraints.always:
            constraints_text += f"always: {'; '.join(schema.constraints.always)}\n"
        if constraints_text:
            sections.append(Section("constraints", constraints_text, 2))

    # Priority 3: Task — NEVER DROP
    task = session.context.task or schema.active_context.task or ""
    if task:
        sections.append(Section("task", f"task: {task}\n", 3))

    # Priority 4: Known Issues
    issues = session.context.known_issues or schema.known_issues or []
    if issues:
        sections.append(Section("issues", f"issues: {'; '.join(issues)}\n", 4))

    # Priority 5: Active Files
    files = session.context.active_files or schema.active_context.files or []
    if files:
        sections.append(Section("files", f"files: {', '.join(files)}\n", 5))

    # Priority 6: Notes
    notes = session.context.notes or schema.notes or []
    if notes:
        sections.append(Section("notes", f"notes: {'; '.join(notes)}\n", 6))

    # Priority 7: Git Summary
    if session.context.git_summary:
        sections.append(Section("git", f"git: {session.context.git_summary}\n", 7))

    # Priority 8: Conventions
    if schema.conventions:
        conv_text = ""
        if schema.conventions.naming:
            conv_text += f"naming: {schema.conventions.naming}\n"
        if schema.conventions.units:
            conv_text += f"units: {schema.conventions.units}\n"
        if schema.conventions.patterns:
            conv_text += f"patterns: {'; '.join(schema.conventions.patterns)}\n"
        if conv_text:
            sections.append(Section("conventions", conv_text, 8))

    # Priority 9: Shell Commands — ALWAYS DROP FIRST
    cmds = session.context.shell_cmds or []
    if cmds:
        sections.append(Section("shell_cmds", f"cmds: {'; '.join(cmds)}\n", 9))

    return sections


def compile(
    schema: SchemaCtx,
    session: SessionCtx,
    config: Config,
    budget: Optional[int] = None,
) -> CompiledContext:
    """Compile context from schema + session, applying priority eviction."""
    budget = budget or config.token_budget.reserved
    hard_limit = config.token_budget.hard_limit
    sections = make_sections(schema, session, config)

    # Sort by priority (highest first)
    sections.sort(key=lambda s: s.priority)

    # Evict lowest priority sections until under budget
    kept = list(sections)
    dropped = []

    total = sum(s.tokens for s in kept)
    while total > budget:
        lowest = kept[-1]
        if lowest.priority <= 3:
            raise ContextTooLargeError(total, budget)
        dropped.append(kept.pop())
        total = sum(s.tokens for s in kept)

    return CompiledContext(kept, dropped, budget)


def emit_yaml(ctx: CompiledContext) -> str:
    """Emit compiled context as YAML-formatted string."""
    lines = [f"# ctxpack — compiled context", f"# tokens: {ctx.total_tokens}/{ctx.budget}"]
    for section in ctx.sections_kept:
        lines.append("")
        lines.append(section.content.rstrip())
    if ctx.sections_dropped:
        lines.append("")
        lines.append(f"# dropped: {', '.join(s.name for s in ctx.sections_dropped)}")
    return "\n".join(lines) + "\n"


def emit_system_prompt(ctx: CompiledContext) -> str:
    """Emit compiled context as terse system prompt block."""
    lines = ["# Project context [ctxpack]"]
    for section in ctx.sections_kept:
        for line in section.content.strip().split("\n"):
            lines.append(line)
    lines.append(f"# {ctx.total_tokens} tokens")
    return "\n".join(lines) + "\n"


def emit_mcp_response(ctx: CompiledContext) -> dict:
    """Emit compiled context as MCP response dict."""
    result = {"token_count": ctx.total_tokens, "budget": ctx.budget, "sections": {}}
    for section in ctx.sections_kept:
        result["sections"][section.name] = section.content.strip()
    if ctx.sections_dropped:
        result["sections_dropped"] = [s.name for s in ctx.sections_dropped]
    return result
```

### 7. Audit Engine — Stub
```python
# audit.py — Stub implementation for Phase 4
# Full implementation in Phase 8

from ctxpack.compiler import compile
from ctxpack.compiler import CompiledContext
from ctxpack.models.schema import SchemaCtx
from ctxpack.models.session import SessionCtx
from ctxpack.config import Config


def audit(schema: SchemaCtx, session: SessionCtx, config: Config) -> dict:
    """Run a token budget audit. Returns structured audit data."""
    ctx = compile(schema, session, config)
    result = {
        "sections": [],
        "total_tokens": ctx.total_tokens,
        "budget": ctx.budget,
        "warnings": [],
        "stale_files": [],
        "resolved_issues": [],
    }
    for section in ctx.sections_kept:
        result["sections"].append({
            "name": section.name,
            "tokens": section.tokens,
            "priority": section.priority,
            "status": "kept",
        })
    for section in ctx.sections_dropped:
        result["sections"].append({
            "name": section.name,
            "tokens": section.tokens,
            "priority": section.priority,
            "status": "dropped",
        })
    # Warn if approaching budget
    if ctx.total_tokens >= config.token_budget.warn_at:
        result["warnings"].append(
            f"Token usage ({ctx.total_tokens}) exceeds warning threshold ({config.token_budget.warn_at})"
        )
    return result
```

---

## VALIDATION TARGETS

Before considering Phase 4 complete:
1. All unit tests from Phase 3 that test compiler, models, and config must pass
2. No mypy violations in any created file
3. Deterministic token counts: same inputs → same token count every time
4. Compiler is pure: no filesystem operations, no network calls

---

## FROZEN MODULES (After Phase 4)

After Phase 4 completes, these modules are frozen:
- `ctxpack/compiler.py` — interfaces and core algorithm locked
- `ctxpack/models/` — schemas locked
- `ctxpack/config.py` — config structure locked

---

## OUTPUT FORMAT

Produce full file content for every created file. Then produce the IMPLEMENTATION DIGEST:

```yaml
---IMPLEMENTATION DIGEST---
files_created:
  - ctxpack/__init__.py
  - ctxpack/models/__init__.py
  - ctxpack/models/schema.py
  - ctxpack/models/session.py
  - ctxpack/config.py
  - ctxpack/compiler.py
  - ctxpack/audit.py
modules_complete: [__init__, models/schema, models/session, config, compiler]
modules_stubbed: [audit]
compiler_pure: true
compiler_interfaces_locked: true
validation_passing:
  - unit_tests: ALL
  - mypy_strict: PASS
  - deterministic_tokens: CONFIRMED
---END IMPLEMENTATION DIGEST---
```
