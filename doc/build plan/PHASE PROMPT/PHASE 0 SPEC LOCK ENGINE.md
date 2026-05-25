# PHASE 0 — SPEC LOCK ENGINE

## Overview

**Mode:** SPEC
**Purpose:** Create immutable system specifications for ctxpack before any code exists. This prevents architectural drift by locking down the "what" before anyone writes the "how."
**Input:** Master System Prompt (paste above)
**Output:** SPEC DIGEST (under 200 tokens)

---

## System Prompt

```
[MASTER SYSTEM PROMPT — paste from MASTER_SYSTEM_PROMPT.md]

CURRENT MODE: SPEC

You are operating in SPEC mode. You may ONLY write specifications, events, invariants, state models, and failure matrices. You may NOT write code, create implementations, or design data structures.
```

---

## GOAL

Create a complete, internally consistent set of immutable system specifications for ctxpack that will govern every subsequent phase. The specifications must be detailed enough that a developer unfamiliar with the project could implement ctxpack from them alone.

---

## DELIVERABLES

### 1. SPEC.md — System Specification Document

Write a comprehensive specification covering:

#### Problem Statement
```markdown
## Problem
LLM-assisted development sessions suffer from context loss: every new chat starts from zero.
Developers re-explain project identity, conventions, current tasks, known issues, and constraints
in every session. This is repetitive, error-prone, and limits the effectiveness of LLM coding assistants.

## Target Users
- Individual developers using Claude Code, ChatGPT, or any LLM coding assistant
- Teams sharing project context across multiple developers
- CI/CD pipelines that need deterministic context injection
```

#### User Journey
```markdown
## User Journey
1. Developer starts work in a repo → types `/ctxpack`
2. ctxpack detects `.ctx/` directory → loads schema + session state
3. ctxpack compiles token-budgeted context → injects into LLM system prompt
4. Developer works with LLM, making changes, running commands
5. Session ends (idle/SIGHUP/explicit) → ctxpack extracts changes
6. Extracted context presented for verification → developer confirms/edits
7. Confirmed context saved → available for next session
```

#### Core Loop
```markdown
## Core Loop (Deterministic)
  /ctxpack init     → scaffold .ctx/ in empty repo
  /ctxpack          → restore context at session start
  [work session]    → watcher monitors for session end
  [trigger]         → idle / SIGHUP / explicit / commit hook
  extract           → git diff, @ctx: parsing, shell history, notes
  compile           → token budget enforcement + priority eviction
  verify            → rich TUI diff display + user confirmation
  save              → atomic write to session.yaml + history archive
```

#### Non-Goals
```markdown
## Non-Goals (explicitly excluded)
- ctxpack is NOT a build system
- ctxpack is NOT a package manager
- ctxpack is NOT a CI/CD platform
- ctxpack is NOT an IDE
- ctxpack is NOT a general knowledge base
- ctxpack does NOT replace git
- ctxpack does NOT send telemetry
- ctxpack does NOT require network access
```

#### Supported Platforms
| Platform | Support Level | Notes |
|----------|--------------|-------|
| Linux (x86_64, aarch64) | Full | Primary target. All shells supported. |
| macOS (Intel, Apple Silicon) | Full | SIGHUP detection, file watching. |
| Windows (10+, 11) | Full | PowerShell and Git Bash support. No SIGHUP. File watching via watchdog. |

#### Runtime Constraints
| Constraint | Specification |
|------------|--------------|
| Python version | 3.11+ (3.10 may work but not officially supported) |
| Session start latency | < 2 seconds from command to context injected |
| Memory footprint | < 50MB peak during extraction |
| Compilation time | < 500ms for context compilation |
| Git operations | 5-second timeout — skip gracefully if exceeded |
| Watcher CPU usage | < 1% idle (watchdog-based file monitoring) |

#### Performance Constraints
| Metric | Target | Hard Limit |
|--------|--------|------------|
| Token budget (reserved) | 800 tokens | 900 tokens (hard_limit) |
| Token budget (warn) | 700 tokens | — |
| Digest size | 200 tokens | — |
| History retention | 30 days | Configurable |
| Idle timeout | 30 minutes | Configurable |
| Verify timeout | 300 seconds | Configurable |

#### Security Constraints
- No credentials, API keys, or secrets stored in any .ctx/ file
- No network communication (MCP server is optional and opt-in)
- All file writes use atomic write pattern (tmp + rename)
- Shell history is read-only — never modified
- Only read-only git operations (git diff, git log)
- No execution of arbitrary user files

#### Portability Requirements
- All persisted paths must be relative to repo root
- No hardcoded paths in any configuration
- Cross-platform path handling via pathlib exclusively
- Shell dispatch for bash, zsh, fish, PowerShell
- Line ending awareness (LF for shell scripts, OS-native for config)

#### Deterministic Guarantees
| Guarantee | Mechanism | Enforcement |
|-----------|-----------|-------------|
| Token counts reproducible | tiktoken cl100k_base encoding | Runtime check |
| Compiler output deterministic | Pure function, no I/O | Architecture rule |
| Priority eviction ordered | Numeric priority field, stable sort | Test coverage |
| Session save atomic | tmp file + fsync + rename | Invariant check |
| History archive deterministic | Timestamp-based naming | Format rule |
| Digest format consistent | Template with required fields | Phase output rule |

### 2. EVENTS.yaml — System Events

Define all system events in YAML format:

```yaml
events:

  SESSION_START:
    trigger: "User runs /ctxpack in initialized repo"
    source: "session.py::SessionManager.start()"
    debounce: false
    persistence: "Writes .ctx/.session_start"
    recovery: "If .session_start exists on start, overwrite (restart session)"
    downstream_consumers:
      - watcher.py (begins monitoring)
      - extractor.py (uses as git diff reference)

  SESSION_END:
    trigger: "Watcher detects idle/SIGHUP/explicit/commit"
    source: "watcher.py::SessionWatcher callback"
    debounce: true
    debounce_window: "5 seconds"
    persistence: "Triggers extract → compile → verify → save flow"
    recovery: "If save interrupted, .ctx/.pending_verify preserves state"
    downstream_consumers:
      - extractor.py (begins extraction)
      - verifier.py (displays TUI)
      - history.py (archives session)

  VERIFY_PENDING:
    trigger: "Save flow started but verify not yet confirmed"
    source: "extractor.py → verifier.py handoff"
    debounce: false
    persistence: "Writes .ctx/.pending_verify with serialized session"
    recovery: "On next session start, check .pending_verify → defer verify"
    downstream_consumers:
      - session.py (checks on start)
      - verifier.py (shows pending verify before context injection)

  SAVE_REQUESTED:
    trigger: "User explicitly types /ctxpack save"
    source: "cli.py::save command"
    debounce: false
    persistence: "Writes .ctx/.saving flag file"
    recovery: "If .saving exists on start, clean up and log warning"
    downstream_consumers:
      - watcher.py (detects .saving file → triggers SESSION_END)

  RESTORE_REQUESTED:
    trigger: "User types /ctxpack restore [date]"
    source: "cli.py::restore command"
    debounce: false
    persistence: "Reads from history archive, does not write"
    recovery: "If restore fails, print error and keep current state"
    downstream_consumers:
      - history.py::HistoryManager.restore()

  IDLE_TIMEOUT:
    trigger: "No file changes detected for config.idle_minutes"
    source: "watcher.py::IdleHandler"
    debounce: false
    persistence: "None (trigger only)"
    recovery: "If idle detected mid-save, reset timeout"
    downstream_consumers:
      - watcher.py (calls on_end callback with "idle")

  COMPILE_REQUESTED:
    trigger: "Any code path needing compiled context"
    source: "session.py / cli.py / mcp_server.py"
    debounce: false
    persistence: "None (in-memory compilation)"
    recovery: "If compilation fails (budget exceeded), raise ContextTooLargeError"
    downstream_consumers:
      - cli.py (compile command)
      - session.py (start flow)
      - mcp_server.py (get_context tool)

  AUDIT_REQUESTED:
    trigger: "User types /ctxpack audit"
    source: "cli.py::audit command"
    debounce: false
    persistence: "None (in-memory audit, displayed to user)"
    recovery: "If schema unreadable, print degraded audit"
    downstream_consumers:
      - audit.py (runs audit engine)
      - compiler.py (token analysis)

  COMMIT_DETECTED:
    trigger: "Git post-commit hook creates .ctx/.commit_hook"
    source: "hooks/post-commit.sh"
    debounce: false
    persistence: "Writes .ctx/.commit_hook (empty flag file)"
    recovery: "If .commit_hook exists but stale (>60s), treat as missed trigger"
    downstream_consumers:
      - watcher.py (detects file → triggers SESSION_END)
```

### 3. INVARIANTS.md — Immutable Repository Guarantees

Define guarantees that must NEVER be violated:

```markdown
# ctxpack — System Invariants

## Persistence Invariants
1. `session.yaml` MUST NEVER be committed to git (listed in .gitignore)
2. `schema.ctx.yaml` MUST ALWAYS be committed to git (NOT in .gitignore)
3. No absolute paths MAY be persisted in any .ctx/ file
4. All file writes MUST be atomic (write to .tmp → fsync → rename)
5. The last history snapshot MUST NEVER be pruned, regardless of age

## Determinism Invariants
6. The compiler MUST produce identical output for identical inputs
7. Token counts MUST be reproducible across runs and platforms
8. Section priority eviction MUST use stable ordering (priority, then insertion order)
9. All emitted formats MUST include a token count footer
10. The compiler MUST NOT perform any I/O (pure function)

## Behavioral Invariants
11. The watcher MUST run as a daemon thread
12. The watcher MUST NOT block the main process on any trigger
13. Git operations MUST timeout after 5 seconds
14. Shell history reading MUST be best-effort (silent skip on failure)
15. Non-TTY sessions MUST auto-confirm verify without interactive prompt
16. Context output MUST NEVER exceed the hard_limit (900 tokens)

## Architecture Invariants
17. compiler.py MUST NOT import watcher.py, verifier.py, or mcp_server.py
18. watcher.py MUST NOT import compiler.py or verifier.py
19. All pydantic models MUST use Pydantic v2 (BaseModel, model_validator, field_validator)
20. All file paths MUST use pathlib.Path
21. No module MAY have circular dependencies
22. The MCP server MUST be optional (graceful degradation if httpx missing)
```

### 4. STATE.md — .ctx Artifact Lifecycle

Define the lifecycle of every file:

```markdown
# .ctx Artifact Lifecycle Table

| File | Owner | Readers | Atomicity | Recovery | Deletion Semantics | Corruption Behavior |
|------|-------|---------|-----------|----------|--------------------|--------------------|
| schema.ctx.yaml | Human | compiler, extractor, verifier | Not required (human-edited) | Re-create from git checkout | Manual human deletion only | Print validation error with field details; do not continue |
| session.yaml | ctxpack (auto) | compiler, session, verifier | Required (tmp+rename) | Prev session available in history/ | Auto-overwritten on save; manual delete → fresh start | Move to .corrupted; continue with empty session |
| config.yaml | Human | compiler, verifier, watcher | Not required | Use built-in defaults | Manual human deletion only | Use defaults; log warning |
| history/YYYY-MM-DD_HHmm.yaml | ctxpack (auto) | history, session | Required (tmp+rename) | Never deleted unless pruned | Auto-pruned by age (configurable) | Skip corrupt entry; log warning; continue |
| .session_start | ctxpack (temp) | extractor, session | Not required | Overwritten on next start | Deleted on save | Delete and recreate on next start |
| .session_notes | ctxpack (temp) | extractor | Not required | Content consumed by extractor on save | Deleted on save (after extraction) | Best-effort parse; truncate corrupt lines |
| .pending_verify | ctxpack (temp) | session, verifier | Required | Preserved across crashes | Deleted after verify shown or on start if stale (>24h) | Parse error → delete and create fresh extraction |
| .commit_hook | ctxpack (temp) | watcher | Not required | Empty file; always recreatable | Deleted on session save | Re-create on next commit |
| .saving | ctxpack (temp) | watcher | Not required | Stale .saving cleaned on next start | Deleted after save completes | Clean on next session start |
| .injected_context | ctxpack (temp) | Claude Code (via --context-file) | Not required | Regenerated on next /ctxpack | Deleted on session save | Regenerate on next /ctxpack |
| .watcher_heartbeat | ctxpack (temp) | watcher, status | Not required | Restarted on next session start | Deleted on session end | Stale heartbeat → print warning in status |
```

### 5. FAILURE_MATRIX.md — Known Failure Scenarios

Enumerate every failure mode with detection and recovery:

```markdown
# ctxpack — Failure Mode Matrix

| Failure Scenario | Detection | Severity | Recovery |
|-----------------|-----------|----------|----------|
| Corrupted schema.ctx.yaml YAML | Pydantic ValidationError at load | CRITICAL | Print field-level error; exit with instructions to fix |
| Git unavailable or not installed | subprocess.run timeout or FileNotFoundError | MEDIUM | Skip all git-dependent features (diff, commit detection, drift) |
| Shell history file unreadable | PermissionError or FileNotFoundError | LOW | Skip shell_cmds extraction; continue |
| Watcher race on simultaneous triggers | .saving + .commit_hook + idle fire within 5s | MEDIUM | Debounce: ignore triggers during active save flow |
| No TTY available | sys.stdout.isatty() returns False | LOW | Auto-confirm verify; log to session.yaml |
| Locked file on save (.yaml.tmp creation fails) | OSError on write | CRITICAL | Retry 3x with 100ms backoff; if still locked, print error and preserve data in .pending_verify |
| Partial save (power loss during write) | .yaml.tmp exists but target missing | MEDIUM | On next start, check for .yaml.tmp → recover if newer than target |
| Power loss during session | .session_start exists without matching session.yaml | LOW | On next start, detect orphaned session → run recovery extraction |
| Stale drift references (schema unchanged >7 days) | File mtime check on start | LOW | Print informational warning; continue |
| Missing .ctx/config.yaml | FileNotFoundError on load | LOW | Use built-in defaults; log message |
| Schema field too large (e.g., 1000-token constraints list) | ContextTooLargeError at compile | CRITICAL | Print helpful message: "Your constraints alone exceed the budget. Shorten constraints or increase budget in config.yaml" |
| Concurrent ctxpack processes (two terminals) | Race condition on .session_start write | MEDIUM | Second process detects existing .session_start → warn: "Session already active in another terminal" |
| MCP port 6754 in use | OSError on bind | LOW | Print error: "Port 6754 in use. Specify --port or kill the existing process" |
```

---

## OUTPUT FORMAT

Produce all 5 files with full content. Each file must be complete and internally consistent.

After all files, produce the SPEC DIGEST:

```yaml
---SPEC DIGEST---
spec_version: "0.1.0"
core_events:
  - SESSION_START
  - SESSION_END
  - VERIFY_PENDING
  - SAVE_REQUESTED
  - RESTORE_REQUESTED
  - IDLE_TIMEOUT
  - COMPILE_REQUESTED
  - AUDIT_REQUESTED
  - COMMIT_DETECTED
system_invariants:
  - session.yaml never committed
  - schema.ctx.yaml always committed
  - no absolute paths persisted
  - compiler pure function
  - token counts reproducible
  - all writes atomic
  - watcher daemon non-blocking
  - context output bounded (hard_limit)
critical_failure_modes:
  - corrupted_yaml
  - git_unavailable
  - partial_save_power_loss
  - budget_exceeded
  - concurrent_sessions
immutable_decisions:
  - compiler is pure (zero I/O)
  - watcher is daemon thread
  - MCP is optional
  - paths are git-relative
  - token budget is hard-enforced
  - session.yaml is auto-managed only
---END SPEC DIGEST---
```
