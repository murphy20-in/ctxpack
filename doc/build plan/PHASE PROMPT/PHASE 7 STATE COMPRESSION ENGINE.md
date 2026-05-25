# PHASE 7 — STATE COMPRESSION ENGINE

## Overview

**Mode:** COMPRESS
**Purpose:** Compress the entire repository engineering state into < 1500 tokens of continuation state. This is the crescendo mechanic in action — distill signal from noise. After Phase 6 repair, the repository has accumulated detailed state. Phase 7 distills only what matters for future phases.
**Input:** REPAIR DIGEST (paste from Phase 6 output)
**Output:** COMPRESSION DIGEST (under 200 tokens)

---

## System Prompt

```
[MASTER SYSTEM PROMPT — paste from MASTER_SYSTEM_PROMPT.md]
[REPAIR DIGEST — paste the REPAIR DIGEST block from Phase 6 output]
[SPEC DIGEST — paste from Phase 0 output]
[REPO GRAPH DIGEST — paste from Phase 1 output]
[CONTRACT DIGEST — paste from Phase 2 output]
[TEST MATRIX DIGEST — paste from Phase 3 output]
[IMPLEMENTATION DIGEST — paste from Phase 4 output]
[VALIDATION DIGEST — paste from Phase 5 output]

CURRENT MODE: COMPRESS

You are operating in COMPRESS mode.
You may ONLY compress existing state. You may NOT add new information, write new code, or modify existing code.
The total output of this phase must be < 1500 tokens.
```

---

## GOAL

Distill all accumulated engineering state (8 phases of work) into a compressed continuation context that can fit in a single LLM prompt along with the next phase's instructions. Think like an editor: what is the signal? Remove the noise. Preserve only what the next phases (8-12) absolutely need to know.

---

## COMPRESSION ALGORITHM

```
Phase 0-6 Inputs (all 7 digests + full state knowledge)
            │
            ▼
    ┌─────────────────┐
    │ Signal Extraction│
    │ 1. Identities    │  ── project identity, architectural decisions
    │ 2. State         │  ── current files, tests passing, violations fixed
    │ 3. Risks         │  ── unresolved issues, deferred violations
    │ 4. Decisions     │  ── key ADRs, design choices
    │ 5. Next steps    │  ── what Phase 8-12 need to know
    └────────┬────────┘
             │
             ▼
    ┌─────────────────┐
    │ Noise Removal   │
    │ ✗ Per-phase details  │
    │ ✗ Fixed violations   │
    │ ✗ Successful tests   │
    │ ✗ Intermediate state │
    └────────┬────────┘
             │
             ▼
    ┌─────────────────┐
    │ Token Budget    │
    │ Target: < 1500  │
    │ Enforce hard    │
    └────────┬────────┘
             │
             ▼
    ┌─────────────────┐
    │ Write 3 files   │
    │ pipeline_state  │
    │ repo_summary    │
    │ engineering_mem │
    └────────┬────────┘
             │
             ▼
    ┌─────────────────┐
    │ COMPRESSION     │
    │ DIGEST (<200 t) │
    └─────────────────┘
```

---

## DELIVERABLES

### 1. pipeline_state.yaml — Current Pipeline State

```yaml
# pipeline_state.yaml — < 500 tokens
# Compressed snapshot of all engineering state after Phase 6.

pipeline:
  current_phase: 7
  completed_phases: [0, 1, 2, 3, 4, 5, 6]
  remaining_phases: [8, 9, 10, 11, 12]

repository:
  repo_hash: sha256[:16]="a1b2c3d4e5f6g7h8"
  architecture_version: "0.1.0"
  total_files: 18
  modified_files: []
  frozen_modules:
    - compiler.py (interfaces locked)
    - models/ (schemas locked)
    - config.py (structure locked)

testing:
  passing_tests: 73
  failing_tests: 0
  test_coverage_percent: 85

quality:
  invariant_status: "ALL_PASS"
  mypy_strict: PASS
  ruff_clean: PASS
  unresolved_risks:
    - MCP server untested (optional dependency)
    - Windows SIGHUP handling not verified
    - History pruning edge cases need review

modules:
  implemented:
    - compiler.py (PURE)
    - models/schema.py
    - models/session.py
    - config.py
    - audit.py (stub)
  unimplemented:
    - cli.py
    - init.py
    - session.py
    - extractor.py
    - verifier.py
    - watcher.py
    - history.py
    - mcp_server.py
    - installer.py
    - shell scripts

repair_history:
  total_violations_fixed: 0  # Set to actual from Phase 6
  deferred_violations: []
  key_repairs:
    - "type annotations added to all function signatures"
    - "datetime.now() replaced with injectable parameter"

runtime_health: STABLE
known_edge_cases:
  - "Empty constraints: defaults to [] not None"
  - "unicode in constraints: counted correctly by tiktoken"
  - "ContextTooLargeError: raised when budget exceeded by priority<=3 sections"
  - "Concurrent watcher triggers: debounced with 5s window"
```

### 2. repo_summary.md — Compressed Repository Intelligence

```markdown
# ctxpack — Repository Summary

## Current Architecture
ctxpack uses a pure-function compiler core with I/O isolated in extractor/watcher modules.
15 Python modules, 4 shell scripts, ~73 pytest tests. Dependency graph is a DAG with
compiler.py at the root (zero I/O deps) and optional MCP server as a leaf.

## Current Runtime Flow
```
/ctxpack → session.py → load schema+session → drift detect → compiler.compile()
  → emit → inject → watcher starts (daemon) → work → trigger → extract → verify → save
```

## Current Stability
- Core models (SchemaCtx, SessionCtx) fully validated with Pydantic v2
- Compiler pure and deterministic — same inputs always produce same outputs
- Token budget enforcement with 9-level priority eviction
- All Phase 3 tests pass (73 tests)

## Highest Risk Systems
1. **Watcher daemon** — threading + signal handling is platform-specific
2. **MCP server** — optional dependency (httpx), no tests yet
3. **Windows support** — no SIGHUP, path separator differences
4. **Shell history parsing** — best-effort, fragile across OS/shell combos

## Unresolved Technical Debt
- audit.py is a stub — needs full implementation
- CLI dispatcher (cli.py) not yet built
- No session orchestration (session.py, watcher.py, verifier.py, history.py)
- No OSS packaging (README, CI, pyproject.toml entry points)

## Next Recommended Phase
Phase 8: Vertical Slice Expansion — implement ONE complete subsystem.
Recommendation: Start with cli.py + init.py (these are prerequisites for all other slices).
```

### 3. engineering_memory.md — Critical Decisions and Patterns

```markdown
# ctxpack — Engineering Memory

## Critical Decisions
- ADR-001: Digests must be < 200 tokens (compression discipline)
- ADR-002: One engine mode per phase (no scope creep)
- ADR-003: Phase 0 specs are immutable (no changes after Phase 0)
- ADR-004: Compiler must be pure (zero I/O, zero side effects)
- ADR-005: All file writes atomic (tmp + fsync + rename)
- ADR-006: Git-relative paths only (no absolute paths)
- ADR-007: Priority-based token eviction (9 levels, 1=never drop)

## Rejected Designs
- DATACLASSES_INSTEAD_OF_PYDANTIC: Rejected — Pydantic v2 validation is required for schema integrity
- GLOBAL_CONFIG_FILE: Rejected — all state must be in repo's .ctx/
- ASYNCIO_WATCHER: Rejected — threading is simpler for this use case
- SQLITE_HISTORY: Rejected — file-based history is simpler and more portable

## Portability Concerns
- signal.SIGHUP is Unix-only — Windows watcher uses file-polling fallback
- os.environ['HOME'] vs Path.home() — always use pathlib
- Shell script line endings — .gitattributes must enforce LF
- PowerShell requires different dispatch mechanism

## Token Budget Lessons
- 800-token default is tight but workable — forces prioritization
- Never-drop sections (identity + constraints + task) average ~500 tokens
- This leaves ~300 tokens for issues + files + notes + conventions + shell_cmds
- Long constraint lists are the most common cause of ContextTooLargeError
- User education: keep constraints under 5 items each

## Repair Patterns
- Missing type annotation: add type hint (simplest fix)
- Nondeterministic call: inject dependency as parameter with default
- Import violation: move import to correct module or add to repo_graph
- Style violation: single-character changes (quote style, spacing)
- Frozen module violation: NEVER fix — Phase 5 must exclude frozen modules
```

---

## COMPRESSION QUALITY CHECKLIST

Before considering Phase 7 complete:

```
[ ] Total output < 1500 tokens (count mentally)
[ ] No new information added (all content is distilled from Phase 0-6)
[ ] No code written or suggested
[ ] All 3 files produced (pipeline_state.yaml, repo_summary.md, engineering_memory.md)
[ ] Token budget fixed cost identified (overhead removed)
[ ] Signal-to-noise ratio maximized (no per-phase details, no trivial info)
[ ] Next phases (8-12) have everything they need to continue
```

---

## OUTPUT FORMAT

Produce all 3 files. Then produce the COMPRESSION DIGEST:

```yaml
---COMPRESSION DIGEST---
total_tokens_used: N  # must be < 1500
phase: 7
completed_phases: [0, 1, 2, 3, 4, 5, 6]
remaining_phases: [8, 9, 10, 11, 12]
implemented_modules: [compiler, models, config]
unimplemented_modules: [cli, init, session, extractor, verifier, watcher, history, mcp_server, installer, shells]
tests_passing: 73
risks_remaining: [watcher_platform, mcp_optional, windows_support]
next_recommended: "Phase 8: cli.py + init.py vertical slice"
summary: Core compiler and models complete. 5 of 15 modules implemented. All tests pass. Ready for vertical slice expansion.
---END COMPRESSION DIGEST---
```
