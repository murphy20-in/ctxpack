# PHASE 2 — CONTRACT ENGINE

## Overview

**Mode:** CONTRACT
**Purpose:** Define ALL Pydantic v2 contracts for every model, result type, event, and error. This is the MOST IMPORTANT phase — contracts are the source of truth for every subsequent phase. No implementation logic — pure type definitions.
**Input:** REPO GRAPH DIGEST (paste from Phase 1 output)
**Output:** CONTRACT DIGEST (under 200 tokens)

---

## System Prompt

```
[MASTER SYSTEM PROMPT — paste from MASTER_SYSTEM_PROMPT.md]
[REPO GRAPH DIGEST — paste the REPO GRAPH DIGEST block from Phase 1 output]

CURRENT MODE: CONTRACT

You are operating in CONTRACT mode in the Contract Engine phase.
You may ONLY define Pydantic v2 models, type aliases, result types, and error classes.
You may NOT write any implementation logic, filesystem access, or side-effecting code.
```

---

## GOAL

Define every type, result, event, error, and constant that ctxpack will use. After this phase, every piece of code written in later phases must reference types defined here. This is the single source of truth for the entire codebase.

---

## RULES

1. **Pydantic v2 only.** Use `BaseModel`, `field_validator`, `model_validator`. No dataclasses for persisted schemas.
2. **No implementation logic.** No methods that perform I/O, no `@property` that reads files, no `__init__` beyond field defaults.
3. **No filesystem access.** Models must be constructable from pure Python data.
4. **No side effects.** `__init__`, validators, and methods must not modify external state.
5. **Strict typing everywhere.** Every field typed. `mypy --strict` must pass.
6. **Every model documented.** Docstring on every class. Field descriptions on every field.
7. **All optional fields default to None or [].** Never use `Optional` without a default.
8. **Result models follow a consistent pattern:** `ok: bool`, `warnings: list[str]`, `errors: list[str]`, `deterministic_hash: str`.

---

## DELIVERABLES

### 1. contracts/models/schema.py — Schema Contracts

```python
from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime


class ProjectConfig(BaseModel):
    """Project identity — the immutable core of every ctxpack project."""
    name: str = Field(..., min_length=1, max_length=100, description="Project name")
    domain: str = Field(..., description="e.g. web-backend, ml-training, embedded-systems")
    lang: list[str] = Field(..., min_length=1, description="Programming languages used")
    entry_point: Optional[str] = Field(None, description="Main entry file path")
    description: Optional[str] = Field(None, max_length=100, description="Brief description")


class Constraints(BaseModel):
    """Constraints that the LLM must follow."""
    never: list[str] = Field(default_factory=list, description="Things the LLM must never do")
    always: list[str] = Field(default_factory=list, description="Things the LLM must always do")


class ActiveContext(BaseModel):
    """Current development focus."""
    task: Optional[str] = Field(None, description="Current task, 1 sentence")
    files: list[str] = Field(default_factory=list, description="Files in active focus")
    branch: Optional[str] = Field(None, description="Current git branch")


class Conventions(BaseModel):
    """Project conventions."""
    naming: Optional[str] = Field(None, description="Naming convention (snake_case, camelCase, etc.)")
    units: Optional[str] = Field(None, description="Unit system")
    patterns: list[str] = Field(default_factory=list, description="Design patterns in use")


class SchemaCtx(BaseModel):
    """schema.ctx.yaml — the human-authored project identity document."""
    project: ProjectConfig
    conventions: Conventions = Field(default_factory=Conventions)
    constraints: Constraints = Field(default_factory=Constraints)
    active_context: ActiveContext = Field(default_factory=ActiveContext)
    known_issues: list[str] = Field(default_factory=list, description="Known bugs/issues")
    notes: list[str] = Field(default_factory=list, description="Freeform notes")

    @field_validator("notes")
    @classmethod
    def validate_notes_length(cls, v: list[str]) -> list[str]:
        for note in v:
            if len(note) > 500:
                raise ValueError(f"Note exceeds 500 characters: {note[:50]}...")
        return v
```

### 2. contracts/models/session.py — Session Contracts

```python
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class SessionContext(BaseModel):
    """The extracted context payload for a session."""
    task: str = Field(default="", description="Current task description")
    active_files: list[str] = Field(default_factory=list, description="Recently changed files")
    known_issues: list[str] = Field(default_factory=list, description="Known bugs/issues")
    notes: list[str] = Field(default_factory=list, description="Session notes")
    git_summary: Optional[str] = Field(None, description="Git diff summary")
    shell_cmds: list[str] = Field(default_factory=list, description="Last meaningful commands")


class SessionCtx(BaseModel):
    """session.yaml — the auto-managed runtime state."""
    project_id: str = Field(..., description="sha256[:8] of absolute repo path")
    project_name: str = Field(..., description="Project name from schema")
    saved_at: datetime = Field(..., description="When session was saved")
    session_number: int = Field(..., ge=1, description="Session counter")
    token_count: int = Field(..., ge=0, description="Tokens used in last compile")
    context: SessionContext = Field(default_factory=SessionContext)
```

### 3. contracts/results.py — Result Models

```python
from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime


class DeterministicResult(BaseModel):
    """Base result model with deterministic hash for all operations."""
    ok: bool
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    deterministic_hash: str = Field(..., description="SHA256 of result content")


class CompileResult(DeterministicResult):
    """Result of a context compilation operation."""
    token_count: int = 0
    budget: int = 800
    sections_kept: list[str] = Field(default_factory=list)
    sections_dropped: list[str] = Field(default_factory=list)


class VerifyResult(BaseModel):
    """Result of the session verification prompt."""
    status: Literal["confirmed", "edited", "skipped", "timeout"]
    confirmed_at: Optional[datetime] = None
    token_count: int = 0
    edit_count: int = 0


class ExtractResult(BaseModel):
    """Result of context extraction from repository state."""
    session: Optional[SessionCtx] = None
    changed_files: list[str] = Field(default_factory=list)
    annotations: dict[str, str] = Field(default_factory=dict)
    has_git: bool = False
    has_shell_history: bool = False
    error_count: int = 0


class StartResult(BaseModel):
    """Result of a session start operation."""
    mode: Literal["init", "restore", "empty"]
    context_block: str = ""
    token_count: int = 0
    drift_warnings: list[str] = Field(default_factory=list)


class SaveResult(DeterministicResult):
    """Result of a session save operation."""
    session_number: int = 0
    archive_path: Optional[str] = None
    tokens_used: int = 0


class AuditResult(BaseModel):
    """Result of an audit operation."""
    sections: list[dict] = Field(default_factory=list)
    total_tokens: int = 0
    budget: int = 800
    warnings: list[str] = Field(default_factory=list)
    stale_files: list[str] = Field(default_factory=list)
    resolved_issues: list[str] = Field(default_factory=list)
```

### 4. contracts/errors.py — Exception Hierarchy

```python
class CtxpackError(Exception):
    """Base exception for all ctxpack errors."""


class ConfigError(CtxpackError):
    """Invalid configuration or missing config file."""


class SchemaError(CtxpackError):
    """Invalid schema.ctx.yaml content."""


class ContextTooLargeError(CtxpackError):
    """Compiled context exceeds hard_limit even after dropping all optional sections."""
    def __init__(self, token_count: int, hard_limit: int):
        self.token_count = token_count
        self.hard_limit = hard_limit
        super().__init__(
            f"Context ({token_count} tokens) exceeds hard limit ({hard_limit}). "
            f"Identity fields alone exceed the budget. "
            f"Shorten constraints or increase budget in config.yaml."
        )


class ContractViolationError(CtxpackError):
    """A contract was violated during implementation."""


class ArchitectureViolationError(CtxpackError):
    """An architecture rule was violated (e.g., module imported from forbidden path)."""


class InvariantViolationError(CtxpackError):
    """A system invariant was violated."""


class AtomicWriteError(CtxpackError):
    """Failed to atomically write a file after retries."""


class GitOperationError(CtxpackError):
    """Git operation failed or timed out."""


class WatcherError(CtxpackError):
    """Watcher subsystem failure."""


class MCPError(CtxpackError):
    """MCP server error."""
```

### 5. contracts/constants.py — System Constants

```python
from pathlib import Path

# ── Filenames ──
DOT_CTX_DIR = ".ctx"
SCHEMA_FILENAME = "schema.ctx.yaml"
SESSION_FILENAME = "session.yaml"
CONFIG_FILENAME = "config.yaml"
HISTORY_DIR = "history"
SESSION_START_FILE = ".session_start"
SESSION_NOTES_FILE = ".session_notes"
PENDING_VERIFY_FILE = ".pending_verify"
COMMIT_HOOK_FILE = ".commit_hook"
SAVING_FILE = ".saving"
INJECTED_CONTEXT_FILE = ".injected_context"
WATCHER_HEARTBEAT = ".watcher_heartbeat"

# ── Token Budget ──
DEFAULT_TOKEN_BUDGET = 800
WARN_AT_TOKENS = 700
HARD_LIMIT_TOKENS = 900
DIGEST_BUDGET_TOKENS = 200

# ── Timeouts ──
DEFAULT_IDLE_MINUTES = 30
DEFAULT_VERIFY_TIMEOUT_SECONDS = 300
GIT_OPERATION_TIMEOUT_SECONDS = 5
WATCHER_HEARTBEAT_INTERVAL_SECONDS = 15
STALE_PENDING_VERIFY_HOURS = 24

# ── Retry Policies ──
ATOMIC_WRITE_MAX_RETRIES = 3
ATOMIC_WRITE_RETRY_BACKOFF_MS = [100, 200, 400]

# ── History ──
DEFAULT_HISTORY_KEEP_DAYS = 30
HISTORY_FILENAME_FORMAT = "%Y-%m-%d_%H%M"
PINNED_SUFFIX = ".PINNED"

# ── MCP ──
MCP_DEFAULT_PORT = 6754
MCP_DEFAULT_HOST = "localhost"

# ── Shell ──
SHELL_SCRIPTS_DIR = "shells"
DISPATCH_ALIAS_COMMAND = "alias '/ctxpack'='ctxpack-cli'"

# ── Version ──
VERSION = "0.1.0"
```

### 6. contracts/type_aliases.py — Type Aliases

```python
from typing import TypeAlias, Literal

# Shell types
ShellType: TypeAlias = Literal["bash", "zsh", "fish", "powershell", "unknown"]

# Injection modes
InjectionMode: TypeAlias = Literal["claude_code", "mcp", "stdout"]

# Session end triggers
SessionEndTrigger: TypeAlias = Literal["sighup", "idle", "explicit", "commit"]

# Drift warning types
DriftWarningType: TypeAlias = Literal["missing_file", "resolved_issue", "stale_schema"]

# Event types
EventType: TypeAlias = Literal[
    "SESSION_START", "SESSION_END", "VERIFY_PENDING",
    "SAVE_REQUESTED", "RESTORE_REQUESTED", "IDLE_TIMEOUT",
    "COMPILE_REQUESTED", "AUDIT_REQUESTED", "COMMIT_DETECTED"
]

# Emit formats
EmitFormat: TypeAlias = Literal["yaml", "system", "mcp"]

# Section priorities
SectionPriority: TypeAlias = Literal[1, 2, 3, 4, 5, 6, 7, 8, 9]

# Path (re-export for convenience)
from pathlib import Path
```

---

## OUTPUT FORMAT

Produce all 6 contract file paths with full content. Then produce the CONTRACT DIGEST:

```yaml
---CONTRACT DIGEST---
models_defined:
  - SchemaCtx
  - SessionCtx
  - ProjectConfig
  - ActiveContext
  - Constraints
  - Conventions
  - SessionContext
result_types:
  - CompileResult
  - VerifyResult
  - ExtractResult
  - StartResult
  - SaveResult
  - AuditResult
error_types: 8
constants: 25
type_aliases: 8
pydantic_validation: strict
key_decisions:
  - All result models have deterministic_hash
  - SchemaCtx is human-authored only
  - SessionCtx is machine-managed only
  - Errors are hierarchical (CtxpackError base)
  - Constants are single-source-of-truth
---END CONTRACT DIGEST---
```
