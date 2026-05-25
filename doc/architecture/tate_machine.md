# ctxpack — Session State Machine

## Overview

ctxpack's session lifecycle is governed by a deterministic state machine with five states and well-defined transitions. This document defines each state, the events that trigger transitions, and the actions performed on each transition.

---

## State Diagram

```
                ┌──────────────┐
                │   UNINIT     │  repo has no .ctx/ directory
                └──────┬───────┘
                       │ init
                       ▼
                ┌──────────────┐
                │   READY      │  .ctx/ exists, no active session
                └──────┬───────┘
                       │ /ctxpack (bare)
                       ▼
                ┌──────────────┐
           ┌───▸│   ACTIVE     │  watcher running, session_start written
           │    └──────┬───────┘
           │           │ session end trigger
           │           ▼
           │    ┌──────────────┐
           │    │  EXTRACTING  │  ContextExtractor running
           │    └──────┬───────┘
           │           │ extraction complete
           │           ▼
           │    ┌──────────────┐
           │    │  VERIFYING   │  SessionVerifier TUI displayed
           │    └──────┬───────┘
           │    ┌──────┼──────┬──────┐
           │    │      │      │      │
           │    ▼      ▼      ▼      ▼
           │ CONFIRMED EDITED SKIP TIMEOUT
           │    │      │      │      │
           └────┴──────┘      └──────┘
           │  save & archive      (no save)
           │                      │
           └──────────────────────┘
                      │
                      ▼
               ┌──────────────┐
               │   READY      │  back to idle
               └──────────────┘
```

---

## State Definitions

### UNINIT
**Description:** The repository has no `.ctx/` directory. ctxpack has never been initialized.

| Property | Value |
|----------|-------|
| Entry | Repo detected without `.ctx/` |
| Exit | `init` event |
| Available commands | `init` only |
| Persistence | None |

### READY
**Description:** `.ctx/` directory exists. No session is active. The system is idle and waiting for a session start.

| Property | Value |
|----------|-------|
| Entry | After successful `init` or completed `save` |
| Exit | `start` event |
| Available commands | `start`, `audit`, `compile`, `status`, `history`, `install-shell` |
| Persistence | schema.ctx.yaml, config.yaml, session.yaml (from last save) |

### ACTIVE
**Description:** A session is in progress. The watcher daemon is running, `.session_start` has been written, and the user is working with an LLM.

| Property | Value |
|----------|-------|
| Entry | After successful context injection |
| Exit | Any session end trigger |
| Watcher triggers | SIGHUP, file idle timeout, explicit save, git commit |
| Available commands | `note`, `save` (explicit), `status`, `audit` |
| Persistence | .session_start, .session_notes (appended), .commit_hook (signal) |

### EXTRACTING
**Description:** A session end trigger has fired and the ContextExtractor is gathering context from the repository.

| Property | Value |
|----------|-------|
| Entry | Session end trigger detected |
| Exit | Extraction complete (success or failure) |
| Actions | Git diff scan, @ctx: parsing, shell history read, notes collection |
| Error handling | Best-effort — partial extraction is better than none |
| Persistence | None (extraction is in-memory) |

### VERIFYING
**Description:** The extracted session context is displayed to the user via the rich TUI verifier. The user must confirm, edit, or skip before the session ends.

| Property | Value |
|----------|-------|
| Entry | Extraction complete |
| Exit | User action or timeout |
| Actions | Display diff, token usage, dropped sections; wait for input |
| Timeout | config.verify_timeout_seconds (default 300s) |
| Non-TTY fallback | Auto-confirm silently |

---

## Transition Table

| From | Event | Action | To |
|------|-------|--------|----|
| UNINIT | `init` | Scaffold .ctx/ directory, detect lang, write schema | READY |
| UNINIT | any other | Print "run ctxpack init first", no transition | UNINIT |
| READY | `start` | Load state, drift detect, compile, inject, write .session_start, boot watcher | ACTIVE |
| READY | `audit` | Run audit engine, print results | READY |
| READY | `compile` | Compile context, emit to stdout | READY |
| READY | `status` | Load current session, print summary | READY |
| READY | `history` | List history snapshots | READY |
| READY | `install-shell` | Install shell dispatch function | READY |
| READY | `init` | Print ".ctx/ already exists, nothing to do" | READY |
| ACTIVE | SIGHUP | Start extraction | EXTRACTING |
| ACTIVE | file idle > N min | Start extraction | EXTRACTING |
| ACTIVE | explicit `save` | Start extraction | EXTRACTING |
| ACTIVE | git commit hook | Start extraction | EXTRACTING |
| ACTIVE | `note` | Append to .session_notes | ACTIVE |
| ACTIVE | `status` | Print current session summary | ACTIVE |
| ACTIVE | `audit` | Run audit on current session data | ACTIVE |
| EXTRACTING | extract success | Display verifier TUI | VERIFYING |
| EXTRACTING | extract failure (partial) | Display verifier with warnings | VERIFYING |
| VERIFYING | user confirms | Save session.yaml, archive old to history/, write new session.yaml, cleanup temp files | READY |
| VERIFYING | user edits | Open $EDITOR, re-validate, re-count, then save | READY |
| VERIFYING | user skips | Discard extracted data, no save | READY |
| VERIFYING | timeout | Auto-confirm, save session | READY |
| VERIFYING | non-TTY | Auto-confirm silently, save session | READY |

---

## Error States

### STUCK_ON_VERIFY
The verifier cannot complete because the editor never closes or the terminal is in a broken state.

**Recovery:** After 2x verify_timeout_seconds, force-skip and write a recovery log.

### CORRUPTED_STATE
A persisted file (session.yaml, schema.ctx.yaml) has invalid YAML or fails Pydantic validation.

**Recovery:**
- Corrupted session.yaml → move to `.ctx/session.yaml.corrupted`, continue with default session
- Corrupted schema.ctx.yaml → print error with validation details, do not continue
- Corrupted history file → skip that entry, log warning

### WATCHER_DEAD
The watcher daemon thread crashed or was killed.

**Detection:** On next `status` or `save` command, check if watcher heartbeat file (`.ctx/.watcher_heartbeat`) is older than 60 seconds.

**Recovery:** Log warning, suggest `ctxpack watch` to restart foreground watcher.

---

## State Persistence

Each state maps to specific files on disk:

| State | Files Present | Notes |
|-------|-------------|-------|
| UNINIT | (none) | Repo has no .ctx/ |
| READY | .ctx/schema.ctx.yaml, .ctx/config.yaml, .ctx/session.yaml | All committed/gitignored files exist |
| ACTIVE | + .ctx/.session_start, .ctx/.session_notes | Temp files written |
| EXTRACTING | (same as ACTIVE) | In-memory extraction, no extra files |
| VERIFYING | + .ctx/.pending_verify (if async) | Written during non-blocking verify |

---

## State Machine Invariants

1. **Exactly one active session per repo.** No concurrent sessions.
2. **Session start is idempotent.** Running /ctxpack while ACTIVE rewrites .session_start and restarts the watcher.
3. **State transitions are atomic.** No partial transitions — either the full transition completes or the system returns to the previous state.
4. **The watcher never transitions state directly.** It only fires triggers; the session manager handles transitions.
5. **All temp files are cleaned up on save.** `.session_start`, `.session_notes`, `.pending_verify`, `.saving`, `.commit_hook` are deleted after successful save.
