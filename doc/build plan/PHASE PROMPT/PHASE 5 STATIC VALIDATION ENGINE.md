# PHASE 5 — STATIC VALIDATION ENGINE

## Overview

**Mode:** VALIDATE
**Purpose:** Perform a deterministic repository validation to catalog every violation of contracts, types, architecture rules, invariants, and style guidelines. This phase does NOT repair anything — it only catalogs. Repairs happen in Phase 6.
**Input:** IMPLEMENTATION DIGEST (paste from Phase 4 output)
**Output:** VALIDATION DIGEST (under 200 tokens)

---

## System Prompt

```
[MASTER SYSTEM PROMPT — paste from MASTER_SYSTEM_PROMPT.md]
[IMPLEMENTATION DIGEST — paste the IMPLEMENTATION DIGEST block from Phase 4 output]

CURRENT MODE: VALIDATE

You are operating in VALIDATE mode.
You may ONLY catalog violations. You may NOT fix any violation found.
Every violation must be recorded in both human-readable (VALIDATION_REPORT.md) and machine-readable (violation_report.json) formats.
```

---

## GOAL

Run a complete static analysis of the ctxpack repository. Identify every type error, test failure, import cycle, dead code, side effect leak, nondeterministic behavior, architecture violation, dependency violation, and missing invariant. Do NOT fix anything — produce a complete catalog of all violations.

---

## RULES

1. **DO NOT repair.** Validation only. Every violation must be recorded, not fixed.
2. **Catalog EVERYTHING.** Even minor style issues are violations. The Phase 6 repair engine will prioritize.
3. **Severity classification:** CRITICAL (blocks correctness), HIGH (breaks determinism), MEDIUM (type safety), LOW (style/architecture).
4. **Each violation includes a suggested repair strategy.** Phase 6 will use this as input.
5. **Run the following analyses mentally** (simulate as if you have the actual tools):

---

## VALIDATION CHECKS

### 1. mypy Strict Analysis
Simulate `mypy --strict ctxpack/` and catalog every error:

| Check | What to Look For |
|-------|-----------------|
| Missing type annotations | Functions without parameter or return type hints |
| Implicit Optional | `Optional[str]` without explicit `= None` |
| Any types | `: Any` or inferred Any |
| Incompatible return types | Function returns type that doesn't match signature |
| Incompatible argument types | Argument passed with wrong type |
| Missing imports | Import that fails at type-checking level |
| Untyped decorators | Decorator functions without proper type annotations |

### 2. Ruff Analysis
Simulate `ruff check ctxpack/`:

| Rule Category | Code | What to Check |
|--------------|------|---------------|
| Pycodestyle | E | Indentation, whitespace, line length |
| Pyflakes | F | Unused imports, undefined names |
| isort | I | Import ordering |
| NumPy | N | Naming conventions |
| pyupgrade | UP | Modern Python syntax usage |
| flake8-bugbear | B | Common bugs (mutable defaults, etc.) |
| flake8-simplify | SIM | Opportunities to simplify code |

### 3. Pytest Analysis
Simulate `pytest tests/ -v`:

| Test Outcome | What to Check |
|-------------|---------------|
| Passed | Test completes without assertion error |
| Failed | Test assertion fails |
| Error | Test raises unexpected exception |
| Skipped | Test was skipped (intentional or missing dependency) |

### 4. Import Cycle Analysis
Simulate `pytest-cycles` or manual analysis:

| Check | What to Look For |
|-------|-----------------|
| Compiler → Session | compiler.py imports session.py (forbidden) |
| Watcher → Compiler | watcher.py imports compiler.py (forbidden) |
| Verifier → Extractor | verifier.py calls extractor.py (forbidden) |
| Any reverse dependency | Module imports modules that import it back |

### 5. Dead Code Analysis

| Check | What to Look For |
|-------|-----------------|
| Unused functions | Function defined but never called |
| Unused imports | Import that is never referenced |
| Unreachable code | Code after return/raise |
| Unused private methods | `_method` defined but never called within class |
| Dead branches | `if False:` or condition that can never be True |

### 6. Side Effect Analysis

| Check | What to Look For | Expected |
|-------|------------------|----------|
| Compiler does I/O | Filesystem, network, print calls | ZERO |
| Models do I/O | Filesystem reads in validators | ZERO |
| Config reads at import time | File read at module level | ZERO |
| Global mutable state | Module-level variables modified mid-run | ZERO |

### 7. Determinism Analysis

| Check | What to Look For |
|-------|-----------------|
| Random usage | `random.*` in any module |
| Timestamp usage | `datetime.now()`, `time.time()` without mock |
| Machine-specific paths | `os.environ['HOME']`, platform-specific branches |
| Unstable sort | `.sort()` without key on complex objects |
| Hash randomization | Dict/set iteration order dependency |

---

## DELIVERABLES

### 1. VALIDATION_REPORT.md

```markdown
# ctxpack — Validation Report

## Summary
- **Files analyzed:** [N]
- **Total violations:** [N]
- **CRITICAL:** [N]
- **HIGH:** [N]
- **MEDIUM:** [N]
- **LOW:** [N]
- **Tests passing:** [N]/[N]
- **Tests failing:** [N]

## Failing Tests
| Test | File | Error | Severity |
|------|------|-------|----------|
| test_name | test_file.py:line | AssertionError: ... | CRITICAL |

## Typing Violations
| File | Line | Violation | Severity |
|------|------|-----------|----------|
| compiler.py | 42 | Missing return type annotation | MEDIUM |

## Nondeterministic Behavior
| File | Line | Issue | Severity |
|------|------|-------|----------|
| extractor.py | 15 | Uses datetime.now() | HIGH |

## Mutation Leaks
| File | Line | Issue | Severity |
|------|------|-------|----------|
| config.py | 1 | Module-level mutable list | MEDIUM |

## Race Risks
| File | Line | Issue | Severity |
|------|------|-------|----------|
| watcher.py | 88 | Shared flag without lock | HIGH |
| session.py | 120 | atexit + watcher race on shutdown | MEDIUM |

## Architecture Violations
| File | Line | Issue | Severity |
|------|------|-------|----------|
| compiler.py | 10 | Imports non-allowed module | CRITICAL |

## Dependency Violations
| File | Line | Issue | Severity |
|------|------|-------|----------|
| cli.py | 5 | Import not in repo_graph.yaml | MEDIUM |

## Missing Invariants
| Invariant | Status | Notes |
|-----------|--------|-------|
| session.yaml never committed | ✅ | In .gitignore |
| compiler pure | ⚠️ | Side effect in line 42 |
| atomic writes | ⚠️ | Not yet implemented |
```

### 2. violation_report.json

```json
{
  "meta": {
    "phase": 5,
    "mode": "VALIDATE",
    "analyzed_at": "2026-05-21T00:00:00Z",
    "analyzer_version": "0.1.0"
  },
  "summary": {
    "total_violations": 0,
    "critical": 0,
    "high": 0,
    "medium": 0,
    "low": 0,
    "tests_passing": 0,
    "tests_failing": 0
  },
  "violations": [
    {
      "id": "V001",
      "type": "typing",
      "file": "compiler.py",
      "line": 42,
      "severity": "MEDIUM",
      "message": "Function compile() missing return type annotation for parameter 'schema'",
      "repair_strategy": "Add type hint ': SchemaCtx' to parameter 'schema'"
    },
    {
      "id": "V002",
      "type": "nondeterminism",
      "file": "extractor.py",
      "line": 15,
      "severity": "HIGH",
      "message": "Uses datetime.now() which breaks determinism",
      "repair_strategy": "Inject datetime as parameter with default, or use a deterministic clock fixture"
    }
  ]
}
```

---

## OUTPUT FORMAT

Produce both VALIDATION_REPORT.md and violation_report.json with complete findings. Then produce the VALIDATION DIGEST:

```yaml
---VALIDATION DIGEST---
files_analyzed: 8
total_violations: N
critical_violations: N
high_violations: N
medium_violations: N
low_violations: N
tests_passing: N
tests_failing: N
architecture_violations: N
determinism_violations: N
repair_estimated_effort: LOW / MEDIUM / HIGH
summary: <one-line summary of validation state>
---END VALIDATION DIGEST---
```
