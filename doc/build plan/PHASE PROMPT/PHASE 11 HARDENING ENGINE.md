# PHASE 11 — HARDENING ENGINE

## Overview

**Mode:** AUDIT
**Purpose:** Perform a production hardening audit of the entire ctxpack codebase. Identify every production risk — race conditions, atomic write gaps, corruption recovery gaps, platform incompatibilities, path portability issues, token determinism problems, timeout gaps, crash recovery risks, memory leaks, daemon thread safety issues. Document everything. Fix nothing — this is an audit phase.
**Input:** OSS DIGEST (paste from Phase 10 output)
**Output:** HARDENING DIGEST (under 200 tokens)

---

## System Prompt

```
[MASTER SYSTEM PROMPT — paste from MASTER_SYSTEM_PROMPT.md]
[OSS DIGEST — paste the OSS DIGEST block from Phase 10 output]

CURRENT MODE: AUDIT

You are operating in AUDIT mode in the Hardening Engine phase.
You may ONLY audit and document. You may NOT change any implementation code.
This phase identifies every production risk — next phase (Phase 12) determines PR readiness.
```

---

## GOAL

Identify every production risk in ctxpack before release. For each risk, document its severity, likelihood, impact, and either a mitigation strategy or an explicit acceptance decision. After this phase, we know exactly what risks exist and which are acceptable for v0.1.0.

---

## AUDIT CATEGORIES

### 1. Race Conditions

Check every shared mutable state access across threads:

| Check | Risk | Severity |
|-------|------|----------|
| Watcher writes .commit_hook while extractor reads it | Race on temp file creation/deletion | MEDIUM |
| Two simultaneous /ctxpack processes in same repo | Race on .session_start write | MEDIUM |
| atexit handler + watcher callback both calling save | Race on session save | HIGH |
| Signal handler (SIGHUP) + file watcher both firing | Race on trigger detection | LOW (debounced) |
| Shell history read + shell process writing history | Race on $HISTFILE read | LOW (best-effort) |

### 2. Atomic Write Verification

Check every file write for atomicity:

| File Written | Atomic? | Risk |
|-------------|---------|------|
| session.yaml | ✅ Must be atomic | Partial session loss if not |
| history/YYYY-MM-DD_HHmm.yaml | ✅ Must be atomic | Corrupted archive if not |
| config.yaml | ❌ Human-edited, not atomic | Acceptable — human is responsible |
| schema.ctx.yaml | ❌ Human-edited, not atomic | Acceptable — human is responsible |
| .session_start | ❌ Temp file, can be recreated | Acceptable — always overwritten |
| .session_notes | ❌ Append-only, loss is minor | Acceptable — best-effort |
| .injected_context | ❌ Temp file, regenerated | Acceptable — always regenerated |

**Recommendation:** All non-human files should use the atomic write pattern from constants.py:
```python
import os, tempfile

def atomic_write(path: Path, content: str) -> None:
    """Write content atomically to path using tmp + rename."""
    tmp = path.with_suffix(".yaml.tmp")
    tmp.write_text(content)
    os.fsync(tmp.open().fileno())
    tmp.rename(path)
```

### 3. Corruption Recovery

Check every file for corruption recovery behavior:

| Scenario | Current Behavior | Adequate? |
|----------|-----------------|-----------|
| schema.ctx.yaml corrupted | ValidationError, exits | ✅ Yes — user must fix manually |
| session.yaml corrupted | Silent failure, continue with empty | ⚠️ Should move to .corrupted and log |
| history file corrupted | Silent skip | ⚠️ Should log warning |
| config.yaml corrupted | Falls back to defaults | ✅ Yes — acceptable |
| .session_notes corrupted | Best-effort parse, truncate bad lines | ✅ Yes — acceptable |

**Gap:** session.yaml corruption should move the corrupt file to `.ctx/session.yaml.corrupted` and log a warning, not silently continue with default session.

### 4. Windows Compatibility

| Feature | Windows | Risk |
|---------|---------|------|
| signal.SIGHUP | Not available (AttributeError) | CRITICAL — must catch and fall back |
| Path("/") vs Path("C:\\") | pathlib handles correctly | ✅ Low risk |
| watchdog file watching | Works via ReadDirectoryChangesW | ✅ Verified |
| Shell scripts (bash/fish) | Not native — WSL/Git Bash only | ✅ Acceptable — documented |
| PowerShell dispatch | PowerShell profile required | ✅ Acceptable |
| File locking semantics | Windows locks open files | HIGH — atomic writes may fail |
| Line endings (CRLF vs LF) | .gitattributes handles normalization | ✅ Low risk |

**Recommendation:** Add Windows-specific SIGHUP handling in watcher.py:
```python
try:
    import signal
    signal.signal(signal.SIGHUP, handler)
except AttributeError:
    # Windows: no SIGHUP, use file polling fallback
    pass
```

### 5. Path Portability

| Check | Result |
|-------|--------|
| All paths use pathlib.Path? | ✅ Yes — enforced in Phase 2 contracts |
| Any os.path.join? | Must verify — should be zero |
| Any hardcoded separators? | Must verify — should be zero |
| Temp paths use Path.tmp? | Must verify |
| Home directory via Path.home()? | Must verify — should use Path.home() not os.environ |

### 6. Token Determinism

| Check | Result |
|-------|--------|
| All token counting uses tiktoken cl100k_base? | ✅ Yes |
| Same inputs → same token count every time? | ✅ Yes (compiler is pure) |
| Encoding handles unicode/emoji/CJK? | ✅ Yes (cl100k_base) |
| Token count stable across platforms? | ✅ Yes (same encoding everywhere) |

### 7. Timeout Behavior

| Operation | Timeout | What Happens on Timeout |
|-----------|---------|------------------------|
| Git diff/log | 5 seconds | Skip git features, continue |
| Verifier input | config.verify_timeout_seconds | Auto-confirm |
| Watcher idle | config.idle_minutes | Trigger session end |
| Atomic write retry | 3 retries, 100/200/400ms backoff | Raise AtomicWriteError |
| MCP server bind | None (immediate) | Port in use → error message |

### 8. Crash Recovery Scenarios

| Crash Point | Recovery | Risk |
|-------------|----------|------|
| During compile (pure — no I/O) | No state to recover | ✅ None |
| During extract (reading git) | Skip that feature, continue | ✅ Low |
| During verify (TUI) | .pending_verify preserves state | ✅ Medium — works for explicit saves |
| During save (atomic write) | .yaml.tmp may exist | ⚠️ Need cleanup on next start |
| During watcher write (temp file) | Temp files remain | ⚠️ Should clean stale temp files on start |
| Power loss mid-write | Atomic write prevents corruption | ✅ Safe |

**Gap:** Add temp file cleanup to session start:
```python
def _cleanup_temp_files(ctx_dir: Path):
    for pattern in ["*.tmp", ".saving", ".commit_hook"]:
        for f in ctx_dir.glob(pattern):
            try:
                f.unlink()
            except OSError:
                pass
```

### 9. Memory Leak Check

| Module | Risk | Notes |
|--------|------|-------|
| compiler.py | None — pure functions | No mutable state |
| extractor.py | Low — reads files into memory | Bounded by repo size |
| watcher.py | Low — daemon thread | One-shot callbacks |
| verifier.py | Low — TUI rendered once | Released after verify |
| session.py | Low — single manager instance | Released on exit |
| mcp_server.py | Medium — persistent HTTP server | Each request is independent |

### 10. Daemon Thread Safety

| Check | Risk |
|-------|------|
| Watcher daemon=True | Thread does not prevent process exit |
| Watcher accesses shared state (ctx_dir path) | Thread-safe if only reads path |
| Watcher calls on_end callback (from main module) | ⚠️ Callback runs in daemon thread — must be thread-safe |
| atexit handler + watcher callback both running | ⚠️ Potential double-save |

---

## DELIVERABLES

### 1. HARDENING_REPORT.md

```markdown
# ctxpack — Hardening Report

## Summary
- **Risks identified:** [N]
- **CRITICAL:** [N] — must fix before release
- **HIGH:** [N] — should fix before release
- **MEDIUM:** [N] — fix in v0.2.0
- **LOW:** [N] — accept as-is

## Critical Risks
| ID | Risk | File | Mitigation |
|----|------|------|------------|
| H001 | SIGHUP not available on Windows | watcher.py:10 | Add try/except AttributeError |
| H002 | Race on session save (atexit + watcher) | session.py | Add save-in-progress flag |

## High Risks
| ID | Risk | File | Mitigation |
|----|------|------|------------|
| H003 | session.yaml corruption silently ignored | session.py | Move to .corrupted, log warning |
| H004 | Stale temp files accumulate | session.py | Clean on start |

## Medium Risks
| ID | Risk | File | Mitigation |
|----|------|------|------------|
| H005 | Double-save from concurrent triggers | watcher.py | Debounce in on_end callback |
| H006 | MCP server port conflict | mcp_server.py | Try next port or print error |

## Low Risks (Accepted)
| ID | Risk | Rationale |
|----|------|-----------|
| H007 | Shell history race on read | Best-effort — acceptable data loss |
| H008 | Temp file deletion race | Files are small, recreation is cheap |
| H009 | Memory not freed after large repo | Repos > 10K files are out of scope |
```

### 2. runtime_risk_matrix.yaml

```yaml
runtime_risk_matrix:
  version: "0.1.0"
  risks:
    - id: H001
      category: "platform_compatibility"
      subsystem: "watcher"
      description: "SIGHUP signal not available on Windows"
      severity: "CRITICAL"
      likelihood: "CERTAIN (on Windows)"
      impact: "Watcher crashes on startup"
      mitigation: "try/except AttributeError around signal.signal()"
      acceptance_criteria: "Watcher starts without error on Windows"
    
    - id: H002
      category: "concurrency"
      subsystem: "session"
      description: "Race condition between atexit handler and watcher callback both calling _save"
      severity: "HIGH"
      likelihood: "OCCASIONAL"
      impact: "Double save attempt — may corrupt session.yaml"
      mitigation: "Thread-safe flag: _save_in_progress = False"
      acceptance_criteria: "Only one save executes per session end"
    
    - id: H003
      category: "corruption_recovery"
      subsystem: "session"
      description: "Corrupted session.yaml silently ignored, fresh session started"
      severity: "HIGH"
      likelihood: "RARE"
      impact: "User loses session context without notification"
      mitigation: "Move to session.yaml.corrupted, print warning"
      acceptance_criteria: "User is notified when session.yaml is corrupted"
```

### 3. unresolved_risks.md — Risks Accepted for v0.1.0

```markdown
# Unresolved Risks (Accepted for v0.1.0)

These risks have been identified but accepted for the v0.1.0 release.
They will be addressed in v0.2.0.

1. **H005: Concurrent trigger debounce** — The 5s debounce window may miss
   a legitimate second trigger. Acceptable because the save flow is idempotent.

2. **H007: Shell history race** — If the user runs a command while ctxpack
   reads $HISTFILE, the command may be missed. Acceptable because shell_cmds
   are lowest-priority and dropped first anyway.

3. **H008: Temp file cleanup on crash** — If ctxpack crashes during a session,
   .session_start and other temp files may remain. Acceptable because they are
   small and cleaned on next session start.

4. **H009: Large repo memory usage** — For repos with >10K files, @ctx:
   annotation scanning may use significant memory. Acceptable for v0.1.0 —
   optimize in v0.2.0 with lazy loading.
```
---

## OUTPUT FORMAT

Produce all 3 audit files. Then produce the HARDENING DIGEST:

```yaml
---HARDENING DIGEST---
risks_identified: N
critical: N
high: N
medium: N
low: N
accepted_for_v0_1_0: [H005, H007, H008, H009]
must_fix_before_release:
  - H001: Windows SIGHUP handling
  - H002: Save race condition
  - H003: session.yaml corruption recovery
  - H004: Stale temp file cleanup
platform_coverage: [macOS, Linux, Windows]
determinism_verified: true
summary: Production hardening audit complete. 4 critical/high risks identified. 4 low risks accepted for v0.1.0.
---END HARDENING DIGEST---
```
