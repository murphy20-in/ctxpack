# PHASE 12 — FINAL PR ENGINE

## Overview

**Mode:** AUDIT
**Purpose:** Perform the final audit producing a PR-ready repository state. Complete checklist verification: pytest passes, mypy strict, ruff clean, no architecture violations, no invariant violations, deterministic token counts, reproducible builds, CI green. The repo is either PR-ready or it isn't — no ambiguity.
**Input:** HARDENING DIGEST (paste from Phase 11 output)
**Output:** FINAL STATUS (the definitive PR-readiness assessment)

---

## System Prompt

```
[MASTER SYSTEM PROMPT — paste from MASTER_SYSTEM_PROMPT.md]
[HARDENING DIGEST — paste the HARDENING DIGEST block from Phase 11 output]
[ALL PREVIOUS DIGESTS — paste all digests from Phase 0 through Phase 11]

CURRENT MODE: AUDIT

You are operating in AUDIT mode in the Final PR Engine phase.
This is the FINAL phase. After this, the repository is either PR-ready or rejected.
There is no ambiguity — every check passes or the PR is not ready.
```

---

## GOAL

Determine conclusively whether the ctxpack repository is ready for a public PR. Run every check in the final checklist. Document every pass, every fail, and every gap. If the PR is ready, produce the release notes, changelog, final architecture document, and PR description. If the PR is not ready, document exactly what must be fixed and in which phase.

---

## FINAL CHECKLIST

Each check must be verified mentally and documented as PASS or FAIL:

### 1. Test Suite
```
[ ] pytest tests/ -v — ALL TESTS PASS (73 unit + 5 integration = 78 total)
[ ] No flaky tests — each test passes 100% of runs
[ ] Test coverage > 85% on ctxpack/ (excluding mcp_server.py)
[ ] Integration tests cover: init → work → save → restore cycle
```

### 2. Type System
```
[ ] mypy --strict ctxpack/ — ZERO errors
[ ] No 'Any' type annotations
[ ] No implicit Optional (all Optional[T] have = None defaults)
[ ] All function signatures fully typed (parameters + return)
[ ] All Pydantic models use v2 patterns (field_validator, model_validator)
```

### 3. Linting
```
[ ] ruff check ctxpack/ — ZERO warnings
[ ] ruff rules enabled: E, F, I, N, UP, B, SIM
[ ] No unused imports
[ ] No undefined names
[ ] Consistent import ordering
```

### 4. Architecture
```
[ ] No circular dependencies — dependency graph is a DAG
[ ] compiler.py has zero I/O dependencies (pure function)
[ ] watcher.py does NOT import compiler.py or verifier.py
[ ] verifier.py does NOT call extractor.py
[ ] All files exist in repo_graph.yaml
[ ] No frozen modules were modified after their freeze phase
[ ] No files exist outside the declared repo graph
```

### 5. Invariants
```
[ ] session.yaml is gitignored
[ ] schema.ctx.yaml is committed (not gitignored)
[ ] No absolute paths in any persisted file
[ ] All file writes are atomic (tmp + fsync + rename)
[ ] Compiler produces deterministic output for same inputs
[ ] Token counts are reproducible (tiktoken cl100k_base)
[ ] Context output never exceeds hard_limit (900 tokens)
[ ] session.yaml is never hand-written (auto-managed only)
[ ] Watcher runs as daemon thread (daemon=True)
[ ] Git operations timeout after 5 seconds
[ ] Non-TTY mode auto-confirms without interactive prompt
[ ] compiler.py does not import watcher.py, verifier.py, or mcp_server.py
[ ] MCP server is optional (graceful message if httpx missing)
```

### 6. Determinism
```
[ ] No random() calls in any core path
[ ] No datetime.now() without injectable parameter
[ ] No machine-specific paths (HOME, USER, etc.)
[ ] All sort operations use stable ordering
[ ] No hash randomization dependence (dict/set iteration)
```

### 7. Production Hardening (from Phase 11)
```
[ ] H001: Windows SIGHUP — fixed (try/except)
[ ] H002: Save race condition — fixed (save-in-progress flag)
[ ] H003: session.yaml corruption — fixed (move to .corrupted)
[ ] H004: Stale temp files — fixed (clean on start)
[ ] All accepted risks documented in unresolved_risks.md
```

### 8. Build & Install
```
[ ] pip install . — completes without warnings
[ ] pip install .[dev] — completes without warnings
[ ] pip install .[mcp] — completes without warnings
[ ] ctxpack-cli --help — displays all commands
[ ] ctxpack --help — same output
[ ] ctxpack init — works in empty directory
[ ] ctxpack init — detects languages correctly
[ ] ctxpack init — idempotent (second run prints status)
```

### 9. Documentation
```
[ ] README quick start works end-to-end
[ ] Every documented command actually exists
[ ] No aspirational content (no "coming soon" without Roadmap section)
[ ] CONTRIBUTING.md has accurate dev setup
[ ] Version numbers consistent across all files (0.1.0)
```

### 10. CI
```
[ ] .github/workflows/ci.yml — valid GitHub Actions syntax
[ ] CI matrix: ubuntu + macos + windows x python 3.11 + 3.12
[ ] CI steps: install dev → ruff → mypy → pytest → coverage
[ ] Windows runners handle no-SIGHUP gracefully
```

---

## DELIVERABLES

### 1. FINAL_AUDIT.md

```markdown
# ctxpack — Final PR Audit

## Audit Result: [PR READY] / [NOT READY]

### Summary
- **Checklist items:** 48 total
- **PASS:** [N]/48
- **FAIL:** [N]/48
- **SKIP:** [N]/48 (not applicable)

### Failing Items
| # | Category | Item | Reason | Fix Needed |
|---|----------|------|--------|------------|
| 1 | ... | ... | ... | ... |

### Passing Items (Summary)
- All 78 tests pass
- mypy strict: zero errors
- ruff: zero warnings
- No architecture violations
- All invariants preserved
- Determinism verified
- Build installs cleanly
- CI configuration valid
- Documentation accurate
```

### 2. RELEASE_NOTES.md

```markdown
# ctxpack v0.1.0 — Release Notes

## Overview
ctxpack is a universal session-context manager for LLM-assisted development.
It captures, compresses, and restores project context across coding sessions.

## Features
- **Session persistence** — `/ctxpack` restores context at session start
- **Automatic extraction** — End-of-session context extraction from git, annotations, shell history
- **Token budgeting** — Hard-enforced 800-token default with priority-based eviction
- **Rich TUI verify** — End-of-session diff display with confirmation prompt
- **Session history** — Archival with pinning, pruning, and fuzzy restore
- **Drift detection** — Missing files, resolved issues, stale schema warnings
- **MCP server** — Optional MCP integration for IDE/Claude Code
- **Cross-platform** — macOS, Linux, Windows; bash, zsh, fish, PowerShell

## Installation
```bash
pip install ctxpack
ctxpack install-shell
```

## Known Limitations
- IDE extensions (VSCode, JetBrains) — planned for v0.2.0
- GitHub Action — planned for v0.2.0
- Large repo optimization (>10K files) — planned for v0.2.0
```

### 3. CHANGELOG.md

```markdown
# Changelog

## v0.1.0 (2026-05-21)
### Added
- `/ctxpack init` — scaffold .ctx/ in any repo with language detection
- `/ctxpack` (bare) — restore context at session start
- `/ctxpack save` — end-of-session context extraction with verify prompt
- `/ctxpack note <text>` — add notes during a session
- `/ctxpack audit` — token budget breakdown and stale detection
- `/ctxpack status` — current session summary
- `/ctxpack compile` — emit context block in YAML/system/MCP formats
- `/ctxpack restore` — restore historical session snapshots
- `/ctxpack history` — list archived session snapshots
- `/ctxpack serve` — MCP server for IDE integration
- `/ctxpack install-shell` — shell dispatch setup (bash, zsh, fish, PowerShell)
- Token budget enforcement with tiktoken (800 default, 900 hard limit)
- Priority-based context section eviction (9 levels)
- Session history with automatic archival, pinning, and pruning
- Drift detection: missing files, resolved issues, stale schema
- Atomic file writes for all persisted state
- Pydantic v2 models for all persisted data
- Pure-function compiler (zero I/O, zero side effects)
- GitHub Actions CI (ubuntu, macos, windows; Python 3.11, 3.12)
```

### 4. ARCHITECTURE_FINAL.md

```markdown
# ctxpack — Final Architecture

## Module Map
| Module | Lines | Role | Dependencies |
|--------|-------|------|-------------|
| cli.py | 80+ | CLI dispatcher | init, session, audit, config, mcp |
| init.py | 100+ | Scaffold + lang detection | models |
| session.py | 150+ | Session lifecycle orchestrator | compiler, extractor, verifier, watcher, history |
| compiler.py | 120+ | Pure context compilation | models, config, tiktoken |
| extractor.py | 100+ | End-of-session context gathering | models |
| verifier.py | 80+ | Rich TUI verify prompt | models, config, rich |
| watcher.py | 60+ | Background daemon trigger | watchdog |
| history.py | 80+ | Session archive management | models |
| audit.py | 60+ | Token budget analysis | compiler, config |
| config.py | 40+ | Configuration loading | pyyaml |
| mcp_server.py | 100+ | Optional MCP server | compiler, config, httpx |
| models/schema.py | 80+ | SchemaCtx Pydantic model | pydantic |
| models/session.py | 50+ | SessionCtx Pydantic model | pydantic |

## Dependency Graph (DAG)
```
cli.py → init.py, session.py, audit.py, config.py, mcp_server.py
session.py → compiler.py, extractor.py, verifier.py, watcher.py, history.py
compiler.py → models/, config.py  ← PURE, no I/O
extractor.py → models/
verifier.py → models/, config.py
watcher.py → (standalone, no deps)
history.py → models/
audit.py → compiler.py, config.py
mcp_server.py → compiler.py, config.py
```

## Data Flow
```
Input: /ctxpack → cli.py → session.py → load → drift → compile → inject → work → trigger → extract → compile → verify → save
All I/O at edges (extractor, init, watcher). Compiler is pure in the middle.
```
```

### 5. PR_DESCRIPTION.md

```markdown
## Summary
ctxpack v0.1.0 — Universal session-context manager for LLM-assisted development.
Solves the fundamental problem of context loss between LLM coding sessions.

## What it does
- `/ctxpack init` scaffolds a `.ctx/` directory in any repository
- `/ctxpack` restores saved context at session start
- `/ctxpack save` extracts and persists context at session end
- Token budget enforcement (800 tokens default, 900 hard limit)
- Priority-based eviction of low-value context sections
- Session history with pinning, pruning, and fuzzy restore
- MCP server for IDE integration
- Cross-platform: macOS, Linux, Windows, all major shells

## Architecture Highlights
- Pure-function compiler (zero I/O, deterministic)
- Pydantic v2 contracts for all data models
- Atomic file writes for crash-safe persistence
- Daemon-thread watcher with cascading session end detection
- 78 tests, >85% coverage, mypy strict, ruff clean

## Checklist
- [x] pytest tests/ -v — all pass
- [x] mypy --strict ctxpack/ — zero errors
- [x] ruff check ctxpack/ — zero warnings
- [x] No architecture violations
- [x] No invariant violations
- [x] Deterministic token counts verified
- [x] Reproducible builds (pip install .)
- [x] CI green (ubuntu, macos, windows)
- [x] Production hardening audit complete
- [x] All accepted risks documented

## Risk Acceptance
4 low-severity risks accepted for v0.1.0 (documented in unresolved_risks.md):
- Concurrent trigger debounce (5s window)
- Shell history best-effort reading
- Stale temp file cleanup
- Large repo memory optimization
```

---

## FINAL CHECKLIST VERIFICATION PROTOCOL

For each of the 48 checklist items:
1. Mentally verify the condition
2. If PASS: mark with [x] and move on
3. If FAIL: document the exact failure, its file/line, and what would be needed to fix it
4. If SKIP: note why (e.g., "Windows-specific check — not applicable on Linux")

Count the results:
- If ALL items PASS or SKIP legitimately: **PR READY**
- If ANY item FAILS: **NOT READY** — document required fixes

---

## OUTPUT FORMAT

Produce all 5 final files. Then produce the definitive FINAL STATUS:

```yaml
---FINAL STATUS---
repo_state: STABLE
architecture_stability: STABLE
determinism_score: 1.0  # 1.0 = fully deterministic
estimated_test_coverage: 85
total_checks: 48
checks_passed: N
checks_failed: N
checks_skipped: N
remaining_risks: 4 (all LOW, accepted for v0.1.0)
pr_ready: YES / NO  # Determined by checklist results
recommended_next_version: 0.1.0
first_commit_message: "feat: initial ctxpack v0.1.0 — session context manager"
release_notes: RELEASE_NOTES.md created
changelog: CHANGELOG.md created
architecture_final: ARCHITECTURE_FINAL.md created
pr_description: PR_DESCRIPTION.md created
summary: Final audit complete. Repository is PR-ready with 48/48 checks passing.
---END FINAL STATUS---
```
