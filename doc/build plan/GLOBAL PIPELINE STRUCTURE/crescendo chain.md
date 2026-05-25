# ctxpack — Crescendo Build Chain

## Pipeline Overview

The crescendo chain is a 13-phase deterministic build pipeline that takes ctxpack from zero to PR-ready. Each phase operates in exactly one **engine mode**, receives a **digest** from the previous phase, and produces a **digest** for the next. This is the "crescendo mechanic" — every phase is slightly more complex than the last, and each one carries forward only the signal that matters.

```
PHASE 0 ──digest──▸ PHASE 1 ──digest──▸ PHASE 2 ──digest──▸ ... ──digest──▸ PHASE 12
  SPEC              CONTRACT            CONTRACT              ...              AUDIT
```

---

## Chain Sequence

| Phase | Name | Engine Mode | Input Digest | Output Digest |
|-------|------|-------------|--------------|---------------|
| **0** | Spec Lock | `SPEC` | Master System Prompt | SPEC DIGEST |
| **1** | Repository Graph | `CONTRACT` | SPEC DIGEST | REPO GRAPH DIGEST |
| **2** | Contracts & Invariants | `CONTRACT` | REPO GRAPH DIGEST | CONTRACT DIGEST |
| **3** | Test Synthesis | `TEST` | CONTRACT DIGEST | TEST MATRIX DIGEST |
| **4** | Minimal Implementation | `IMPLEMENT` | TEST MATRIX DIGEST | IMPLEMENTATION DIGEST |
| **5** | Static Validation | `VALIDATE` | IMPLEMENTATION DIGEST | VALIDATION DIGEST |
| **6** | Repair Engine | `REPAIR` | VALIDATION DIGEST | REPAIR DIGEST |
| **7** | State Compression | `COMPRESS` | REPAIR DIGEST | COMPRESSION DIGEST |
| **8** | Vertical Slice Expansion | `IMPLEMENT` | COMPRESSION DIGEST | SLICE DIGEST |
| **9** | Integration Engine | `IMPLEMENT` | SLICE DIGEST | INTEGRATION DIGEST |
| **10** | OSS Packaging | `IMPLEMENT` | INTEGRATION DIGEST | OSS DIGEST |
| **11** | Hardening Engine | `AUDIT` | OSS DIGEST | HARDENING DIGEST |
| **12** | Final PR Engine | `AUDIT` | HARDENING DIGEST | FINAL STATUS |

---

## Phase Descriptions

### PHASE 0 — Spec Lock Engine
**Mode:** `SPEC`
**Purpose:** Create immutable system specifications before any code exists. Prevents architectural drift.
**Produces:** SPEC.md, EVENTS.yaml, INVARIANTS.md, STATE.md, FAILURE_MATRIX.md
**Key principle:** Lock down the "what" before anyone writes the "how."

### PHASE 1 — Repository Graph Engine
**Mode:** `CONTRACT`
**Purpose:** Generate deterministic repository structure with ownership model, dependency rules, and mutability zones.
**Produces:** repo_graph.yaml, ownership_map.yaml, mutable_zones.yaml, dependency_rules.yaml, ARCHITECTURE_INDEX.md
**Key principle:** Every file, every import, every dependency declared upfront.

### PHASE 2 — Contract Engine
**Mode:** `CONTRACT`
**Purpose:** Define ALL Pydantic v2 contracts for every model, result type, event, and error. No implementation logic — pure type definitions.
**Produces:** contracts/models/, contracts/events/, contracts/results/, contracts/errors.py, contracts/constants.py, contracts/type_aliases.py
**Key principle:** The most important phase. Contracts are the source of truth.

### PHASE 3 — Invariant Test Synthesis Engine
**Mode:** `TEST`
**Purpose:** Generate complete test matrix covering happy paths, edge cases, failure scenarios, race conditions, and platform differences. Tests written BEFORE implementation.
**Produces:** tests/unit/, tests/integration/, tests/failure/, tests/platform/, tests/regression/, tests/coverage_matrix.md
**Key principle:** Tests define acceptance criteria. Implementation fills in the blanks.

### PHASE 4 — Minimal Implementation Engine
**Mode:** `IMPLEMENT`
**Purpose:** Implement ONLY the core: schema loading, config loading, compiler, token counting, deterministic emitters. No watcher, no MCP, no verifier, no shell installers.
**Produces:** Minimal working implementations of core modules
**Key principle:** Smallest diff possible. Compiler must remain pure.

### PHASE 5 — Static Validation Engine
**Mode:** `VALIDATE`
**Purpose:** Perform deterministic repository validation: mypy strict, ruff, pytest, import cycle analysis, dead code analysis, side effect analysis, determinism analysis.
**Produces:** VALIDATION_REPORT.md, violation_report.json
**Key principle:** DO NOT repair. Validation only. Catalog every violation.

### PHASE 6 — Repair Engine
**Mode:** `REPAIR`
**Purpose:** Generate MINIMAL deterministic patches fixing ONLY validated violations from Phase 5. No unrelated refactors, no architectural changes.
**Produces:** Unified diffs, repair_summary.md
**Key principle:** Priority order: correctness → determinism → type safety → architecture → style.

### PHASE 7 — State Compression Engine
**Mode:** `COMPRESS`
**Purpose:** Compress entire repository engineering state into <1500 tokens of continuation state. This is the crescendo mechanic in action — distill signal from noise.
**Produces:** pipeline_state.yaml, repo_summary.md, engineering_memory.md
**Key principle:** Preserve only high-signal state. Remove implementation noise.

### PHASE 8 — Vertical Slice Expansion Engine
**Mode:** `IMPLEMENT`
**Purpose:** Add ONE complete subsystem at a time. Each slice includes contracts, tests, implementation, validation, and repair. Allowed slices: watcher, verifier, history, restore, shell integration, MCP.
**Produces:** Complete vertical slice (contracts + tests + impl + validation + repair)
**Key principle:** No partial subsystems. No cross-system rewrites. One at a time.

### PHASE 9 — Integration Engine
**Mode:** `IMPLEMENT`
**Purpose:** Integrate all vertical slices into deterministic runtime lifecycle. Wire startup flow, shutdown flow, recovery flow, drift reconciliation, concurrency handling.
**Produces:** Runtime lifecycle graph, integration tests
**Key principle:** Integration only. No business logic rewrites. Preserve subsystem isolation.

### PHASE 10 — OSS Packaging Engine
**Mode:** `IMPLEMENT`
**Purpose:** Prepare repository for public open-source release. README, CONTRIBUTING, LICENSE, pyproject.toml, shell installers, CI, issue/PR templates, release notes.
**Produces:** All packaging and documentation files
**Key principle:** Docs must reflect actual implementation. No aspirational content.

### PHASE 11 — Hardening Engine
**Mode:** `AUDIT`
**Purpose:** Production hardening audit: race conditions, atomic writes, corruption recovery, Windows compatibility, path portability, token determinism, timeout behavior, crash recovery, memory leaks, daemon thread safety.
**Produces:** HARDENING_REPORT.md, runtime_risk_matrix.yaml, unresolved_risks.md
**Key principle:** Identify every production risk. Document mitigation or acceptance.

### PHASE 12 — Final PR Engine
**Mode:** `AUDIT`
**Purpose:** Final audit producing PR-ready state. Complete checklist: pytest passes, mypy strict, ruff clean, no architecture/invariant violations, deterministic token counts, reproducible builds, CI green.
**Produces:** FINAL_AUDIT.md, RELEASE_NOTES.md, CHANGELOG.md, ARCHITECTURE_FINAL.md, PR_DESCRIPTION.md
**Key principle:** The repo is either PR-ready or it isn't. No ambiguity.

---

## Digest Handoff Mechanism

Each phase ends by producing a compressed **digest block** in a standardized format:

```
---[DIGEST_NAME]---
key_field_1: value
key_field_2: [list, of, values]
summary: one-line phase summary
---END [DIGEST_NAME]---
```

The digest is pasted at the top of the next phase's prompt, giving the LLM engine compressed context of everything that came before. This is how the crescendo chain maintains continuity across context window boundaries.

### Digest Size Budget

Each digest should be **under 200 tokens** to leave room for the phase's own instructions. The compression discipline is part of the crescendo design — if you can't compress a phase's output into 200 tokens, the phase produced too much noise.

---

## Engine Mode Reference

| Mode | Purpose | Allowed Actions | Forbidden Actions |
|------|---------|-----------------|-------------------|
| `SPEC` | Define immutable specifications | Write specs, events, invariants | Write code, create implementations |
| `CONTRACT` | Define type contracts | Write Pydantic models, type aliases | Write implementation logic |
| `TEST` | Synthesize test matrix | Write pytest tests, fixtures | Write implementations |
| `IMPLEMENT` | Write minimal code | Implement against contracts | Change architecture, speculate |
| `VALIDATE` | Audit code quality | Run analysis, catalog violations | Fix violations |
| `REPAIR` | Fix validated issues | Write minimal patches | Refactor, add features |
| `COMPRESS` | Compress state | Distill high-signal state | Add new information |
| `AUDIT` | Final review | Verify, document, approve | Change implementations |

---

## Recovery Protocol

If a phase fails or produces violations that cannot be resolved:

1. **Do not skip** — the chain is sequential and each digest depends on the previous
2. **Re-run the phase** with additional context about the failure
3. **If fundamentally blocked**, compress current state (mini Phase 7) and restart from the last good digest
4. **Never modify frozen specs** from Phase 0 — they are immutable by design