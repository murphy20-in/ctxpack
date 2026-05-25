# ctxpack — Build Orchestration Guide

## How to Execute the 13-Phase Crescendo Pipeline

This document ties the entire 13-phase build pipeline into an executable sequence. Each phase is a prompt fed to a frontier LLM (Claude Code or equivalent). The output of each phase becomes the input context for the next.

---

## Prerequisites

### Environment Setup
- Python 3.11+ installed
- Working directory: empty folder named `ctxpack/`
- Recommended model: Claude Sonnet 4.6 (or equivalent frontier model with code execution)
- Estimated total build time: 6-10 focused sessions

### File Structure Before Starting
```
ctxpack/                     # Empty directory
```

### What You Need Per Phase
1. The MASTER SYSTEM PROMPT (paste at the top of every phase)
2. The specific PHASE PROMPT for the current phase
3. The DIGEST from the previous phase (paste after MASTER SYSTEM PROMPT)
4. A frontier LLM with code execution capability

---

## Execution Protocol

### Per-Phase Workflow

```
┌─────────────────────────────────────────────────────────┐
│  1. Paste MASTER SYSTEM PROMPT                           │
│  2. Paste previous phase's DIGEST                        │
│  3. Paste current phase's PROMPT                         │
│  4. LLM produces deliverables + digest                   │
│  5. Save digest for next phase                           │
│  6. Save all deliverables to repository                  │
│  7. Phase validation: verify output meets spec           │
│  8. If validation fails → re-run phase with error context │
└─────────────────────────────────────────────────────────┘
```

### Recovery Protocol

If a phase produces violations that cannot be resolved:
1. **Do not skip** — the chain is sequential
2. **Re-run the phase** with additional context about the failure
3. **If fundamentally blocked**, compress current state (mini Phase 7) and restart from the last good digest
4. **Never modify frozen specs** from Phase 0 — they are immutable

### State Management

After each phase, these artifacts are saved:
```
ctxpack/
├── doc/build plan/          # Updated by phase prompts themselves
│   ├── GLOBAL PIPELINE STRUCTURE/
│   ├── MASTER SYSTEM PROMPT/
│   ├── PHASE PROMPT/
│   └── BUILD_ORCHESTRATION.md
├── ctxpack/                 # Source code (created progressively)
│   ├── __init__.py
│   ├── cli.py
│   ├── compiler.py
│   ├── ...
│   └── models/
├── tests/                   # Tests (created in Phase 3)
├── shells/                  # Shell scripts (created in Phase 10)
├── .github/                 # CI (created in Phase 10)
├── .ctx/                    # ctxpack's own dogfooding config
├── pyproject.toml
├── README.md
└── CONTRIBUTING.md
```

---

## Phase Execution Sequence

### Phase 0: Spec Lock Engine
**Mode:** SPEC | **Duration:** ~1 session

Paste sequence:
```
1. MASTER SYSTEM PROMPT
2. PHASE 0 SPEC LOCK ENGINE.md
```

Expected output:
- SPEC.md — full system specification
- EVENTS.yaml — all 9 system events defined
- INVARIANTS.md — all 22 system invariants
- STATE.md — artifact lifecycle for all 12 .ctx files
- FAILURE_MATRIX.md — all 12 failure scenarios

**Success criteria:** All 5 files produced. SPEC DIGEST under 200 tokens.

### Phase 1: Repository Graph Engine
**Mode:** CONTRACT | **Duration:** ~1 session

Paste sequence:
```
1. MASTER SYSTEM PROMPT
2. SPEC DIGEST (from Phase 0)
3. PHASE 1 REPOSITORY GRAPH ENGINE.md
```

Expected output:
- repo_graph.yaml — 18+ files registered
- ownership_map.yaml — 6 subsystems defined
- mutable_zones.yaml — frozen/mutable/restricted/generated classification
- dependency_rules.yaml — 12+ dependency rules
- ARCHITECTURE_INDEX.md — 18+ module descriptions

**Success criteria:** All 5 files produced. DAG verified. No circular deps.

### Phase 2: Contract Engine
**Mode:** CONTRACT | **Duration:** ~1 session

Paste sequence:
```
1. MASTER SYSTEM PROMPT
2. REPO GRAPH DIGEST (from Phase 1)
3. PHASE 2 CONTRACT ENGINE.md
```

Expected output:
- contracts/models/schema.py — 6 Pydantic models
- contracts/models/session.py — 2 Pydantic models
- contracts/results.py — 6 deterministic result types
- contracts/errors.py — 8 exception classes
- contracts/constants.py — 25+ system constants
- contracts/type_aliases.py — 8 type aliases

**Success criteria:** All 6 contract files. Pydantic v2 only. No implementation logic.

### Phase 3: Invariant Test Synthesis Engine
**Mode:** TEST | **Duration:** ~1 session

Paste sequence:
```
1. MASTER SYSTEM PROMPT
2. CONTRACT DIGEST (from Phase 2)
3. PHASE 3 INVARIANT TEST SYNTHESIS ENGINE.md
```

Expected output:
- tests/conftest.py — shared fixtures
- tests/test_models.py — 9 tests
- tests/test_compiler.py — 10 tests
- tests/test_compiler_edge_cases.py — 6 tests
- tests/test_init.py — 11 tests
- tests/test_extractor.py — 10 tests
- tests/test_watcher.py — 8 tests
- tests/test_verifier.py — 10 tests
- tests/test_history.py — 10 tests
- tests/test_session.py — 8 tests
- tests/test_audit.py — 4 tests
- tests/test_mcp.py — 6 tests
- tests/test_integration.py — 5 tests
- tests/coverage_matrix.md

**Success criteria:** All test files. 73+ total tests. Deterministic fixtures.

### Phase 4: Minimal Implementation Engine
**Mode:** IMPLEMENT | **Duration:** ~1 session

Paste sequence:
```
1. MASTER SYSTEM PROMPT
2. TEST MATRIX DIGEST (from Phase 3)
3. PHASE 4 MINIMAL IMPLEMENTATION ENGINE.md
```

Expected output:
- ctxpack/__init__.py
- ctxpack/models/__init__.py + schema.py + session.py
- ctxpack/config.py
- ctxpack/compiler.py (PURE — zero I/O)
- ctxpack/audit.py (stub)

**Success criteria:** Compiler is pure. All unit tests pass. mypy strict passes.

### Phase 5: Static Validation Engine
**Mode:** VALIDATE | **Duration:** ~0.5 session

Paste sequence:
```
1. MASTER SYSTEM PROMPT
2. IMPLEMENTATION DIGEST (from Phase 4)
3. PHASE 5 STATIC VALIDATION ENGINE.md
```

Expected output:
- VALIDATION_REPORT.md
- violation_report.json

**Success criteria:** All violations cataloged. Zero violations fixed (enforced).

### Phase 6: Repair Engine
**Mode:** REPAIR | **Duration:** ~0.5 session

Paste sequence:
```
1. MASTER SYSTEM PROMPT
2. VALIDATION DIGEST (from Phase 5)
3. PHASE 6 REPAIR ENGINE.md
```

Expected output:
- Unified diffs fixing all violations
- repair_summary.md

**Success criteria:** All violations fixed with minimal patches. No regression.

### Phase 7: State Compression Engine
**Mode:** COMPRESS | **Duration:** ~0.5 session

Paste sequence:
```
1. MASTER SYSTEM PROMPT
2. REPAIR DIGEST (from Phase 6)
3. PHASE 7 STATE COMPRESSION ENGINE.md
```

Expected output:
- pipeline_state.yaml (< 500 tokens)
- repo_summary.md (< 500 tokens)
- engineering_memory.md (< 500 tokens)

**Success criteria:** Total < 1500 tokens. No new information. No code written.

### Phase 8: Vertical Slice Expansion Engine
**Mode:** IMPLEMENT | **Duration:** ~3-4 sessions (one per slice)

Paste sequence (repeat for each slice):
```
1. MASTER SYSTEM PROMPT
2. COMPRESSION DIGEST (from Phase 7)
3. PHASE 8 VERTICAL SLICE EXPANSION ENGINE.md
```

Recommended slice order:
| Iteration | Slice | Files Created |
|-----------|-------|---------------|
| 1 | cli.py + init.py | ctxpack/cli.py, ctxpack/init.py |
| 2 | session.py + extractor.py | ctxpack/session.py, ctxpack/extractor.py |
| 3 | watcher.py | ctxpack/watcher.py |
| 4 | verifier.py | ctxpack/verifier.py |
| 5 | history.py | ctxpack/history.py |
| 6 | mcp_server.py | ctxpack/mcp_server.py |
| 7 | installer.py | ctxpack/installer.py |

**Success criteria:** One complete slice per iteration. Contracts + tests + impl + validation + repair all pass.

### Phase 9: Integration Engine
**Mode:** IMPLEMENT | **Duration:** ~1 session

Paste sequence:
```
1. MASTER SYSTEM PROMPT
2. SLICE DIGEST (from last Phase 8 slice)
3. PHASE 9 INTEGRATION ENGINE.md
```

Expected output:
- ctxpack/session.py (full integration wiring)
- tests/test_integration.py
- Runtime lifecycle graph

**Success criteria:** /ctxpack runs the complete flow. No subsystem isolation violations.

### Phase 10: OSS Packaging Engine
**Mode:** IMPLEMENT | **Duration:** ~1 session

Paste sequence:
```
1. MASTER SYSTEM PROMPT
2. INTEGRATION DIGEST (from Phase 9)
3. PHASE 10 OSS PACKAGING ENGINE.md
```

Expected output:
- pyproject.toml, README.md, CONTRIBUTING.md, LICENSE
- shells/ (4 scripts)
- .github/workflows/ci.yml
- .github/ISSUE_TEMPLATE/, .github/PULL_REQUEST_TEMPLATE.md

**Success criteria:** pip install . works. All shell scripts valid. CI config valid.

### Phase 11: Hardening Engine
**Mode:** AUDIT | **Duration:** ~0.5 session

Paste sequence:
```
1. MASTER SYSTEM PROMPT
2. OSS DIGEST (from Phase 10)
3. PHASE 11 HARDENING ENGINE.md
```

Expected output:
- HARDENING_REPORT.md
- runtime_risk_matrix.yaml
- unresolved_risks.md

**Success criteria:** All risks documented. Critical/high risks identified for fixing.

### Phase 12: Final PR Engine
**Mode:** AUDIT | **Duration:** ~0.5 session

Paste sequence:
```
1. MASTER SYSTEM PROMPT
2. HARDENING DIGEST (from Phase 11)
3. PHASE 12 FINAL PR ENGINE.md
```

Expected output:
- FINAL_AUDIT.md
- RELEASE_NOTES.md
- CHANGELOG.md
- ARCHITECTURE_FINAL.md
- PR_DESCRIPTION.md

**Success criteria:** 48/48 checklist items pass. FINAL STATUS declares PR_READY: YES.

---

## Quick Reference

### Digest Flow
```
Phase 0 → SPEC DIGEST → Phase 1 → REPO GRAPH DIGEST → Phase 2 → CONTRACT DIGEST
→ Phase 3 → TEST MATRIX DIGEST → Phase 4 → IMPLEMENTATION DIGEST
→ Phase 5 → VALIDATION DIGEST → Phase 6 → REPAIR DIGEST
→ Phase 7 → COMPRESSION DIGEST → Phase 8 → SLICE DIGEST (per slice)
→ Phase 9 → INTEGRATION DIGEST → Phase 10 → OSS DIGEST
→ Phase 11 → HARDENING DIGEST → Phase 12 → FINAL STATUS
```

### File Creation by Phase

| Phase | Files Created |
|-------|--------------|
| 0 | SPEC.md, EVENTS.yaml, INVARIANTS.md, STATE.md, FAILURE_MATRIX.md |
| 1 | repo_graph.yaml, ownership_map.yaml, mutable_zones.yaml, dependency_rules.yaml, ARCHITECTURE_INDEX.md |
| 2 | 6 contract files (models, results, errors, constants, type_aliases) |
| 3 | 13 test files + coverage_matrix.md + test fixtures |
| 4 | __init__.py, models/, config.py, compiler.py, audit.py (6 files) |
| 5 | VALIDATION_REPORT.md, violation_report.json |
| 6 | unified diffs, repair_summary.md |
| 7 | pipeline_state.yaml, repo_summary.md, engineering_memory.md |
| 8 | 1 vertical slice per iteration (7 iterations total) |
| 9 | session.py (full), integration tests, lifecycle graph |
| 10 | pyproject.toml, README, LICENSE, shells/*, .github/* |
| 11 | HARDENING_REPORT.md, runtime_risk_matrix.yaml, unresolved_risks.md |
| 12 | FINAL_AUDIT.md, RELEASE_NOTES.md, CHANGELOG.md, ARCHITECTURE_FINAL.md, PR_DESCRIPTION.md |

### Total Expected Artifacts
- **Documentation files:** ~25
- **Source files (.py):** ~15
- **Test files:** ~13
- **Shell scripts:** ~4
- **CI/config files:** ~5
- **Total files:** ~60+
