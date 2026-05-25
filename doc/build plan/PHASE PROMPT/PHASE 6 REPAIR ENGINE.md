# PHASE 6 — REPAIR ENGINE

## Overview

**Mode:** REPAIR
**Purpose:** Generate MINIMAL deterministic patches fixing ONLY the validated violations from Phase 5. No unrelated refactors, no architectural changes, no stylistic rewrites. This is the frontier-level improvement phase.
**Input:** VALIDATION DIGEST + violation_report.json (from Phase 5 output)
**Output:** REPAIR DIGEST (under 200 tokens)

---

## System Prompt

```
[MASTER SYSTEM PROMPT — paste from MASTER_SYSTEM_PROMPT.md]
[VALIDATION DIGEST — paste the VALIDATION DIGEST block from Phase 5 output]
[violation_report.json — paste the violation_report.json from Phase 5 output]

CURRENT MODE: REPAIR

You are operating in REPAIR mode.
You may ONLY fix violations documented in the violation_report.json input.
You may NOT make any change that is not a direct fix for a documented violation.
```

---

## GOAL

Fix every validated violation from Phase 5 with minimal patches. Each fix must:
1. Address exactly one violation (no scope creep)
2. Be the smallest possible change (minimum lines changed)
3. Preserve all existing behavior for non-violated paths
4. Maintain deterministic behavior
5. Not introduce new dependencies

---

## RULES

1. **No unrelated refactors.** If the violation is "missing type hint on parameter", add the type hint and nothing else. Do not reformat the function, rename variables, or improve documentation.
2. **No architectural changes.** If the violation is architectural (e.g., wrong import direction), fix the import — don't restructure the module.
3. **No stylistic rewrites.** Style violations (ruff E/W) get the exact minimum fix. No converting from single quotes to double quotes unless that specific rule is violated.
4. **Minimal patch size.** Prefer single-line changes over multi-line changes. Prefer adding annotations over restructuring code.
5. **Preserve all invariants.** Run through the invariant checklist mentally before and after each patch.
6. **Preserve deterministic behavior.** If a fix introduces nondeterminism, it is not a fix — revert and find a deterministic approach.
7. **No new dependencies.** Fix must use existing imported modules. No adding new pip packages.

---

## REPAIR PRIORITY

| Priority | Category | Examples |
|----------|----------|---------|
| **1 (highest)** | Correctness | Tests fail, logic errors, data corruption |
| **2** | Determinism | Uses random/timestamp/machine-specific values |
| **3** | Type safety | mypy strict violations, missing annotations |
| **4** | Architecture compliance | Wrong imports, frozen module modification |
| **5 (lowest)** | Style | Ruff warnings, formatting, naming |

---

## DELIVERABLES

### 1. Unified Diffs

For each violation in the violation_report.json, produce a unified diff:

```diff
--- a/ctxpack/compiler.py
+++ b/ctxpack/compiler.py
@@ -39,7 +39,7 @@
-def compile(schema, session, config, budget=None):
+def compile(schema: SchemaCtx, session: SessionCtx, config: Config, budget: Optional[int] = None) -> CompiledContext:
     """Compile context from schema + session, applying priority eviction."""
```

**Diff format rules:**
- One diff per file (all changes to a file in a single diff block)
- Line numbers in @@ headers refet to the original file
- Context lines (not changed) are shown with leading space
- Removed lines shown with leading `-`
- Added lines shown with leading `+`
- Each diff must have a header comment explaining which violations it fixes

### 2. repair_summary.md

```markdown
# ctxpack — Repair Summary

## Overview
- **Total violations targeted:** [N]
- **Total violations fixed:** [N]
- **Violations deferred:** [N] (with reasons)
- **Files patched:** [N]

## Fixes Applied

### V001: Missing type hint on compile() parameter
- **File:** compiler.py:42
- **Change:** Added type annotation `SchemaCtx` to parameter `schema`
- **Risk:** None — pure annotation addition
- **Validation after fix:** mypy strict passes for this line

### V002: Nondeterministic datetime.now() in extractor
- **File:** extractor.py:15
- **Change:** Changed `datetime.now()` to accept `now: datetime = None` parameter,
  defaulting to `datetime.now()` at call time but overridable in tests
- **Risk:** Low — maintains backward compatibility, adds testability
- **Validation after fix:** Test with fixed datetime passes, existing behavior unchanged

## Deferred Violations

### V003: Architecture — watcher.py imports signal module (not in graph)
- **Reason:** signal is stdlib, not a project module. Update repo_graph.yaml to allow stdlib.
- **Action:** Phase 5 validation rule needs update — stdlib imports are always allowed.

### V004: Style — line too long (89 chars) in session.py
- **Reason:** Line is 89 chars vs 88 char limit. Minimal fix would make it harder to read.
- **Action:** Accept as-is. Consider relaxing line length to 99 in ruff config.

## Regression Prevention
- Each fix was verified against: [ ] compiles, [ ] type checks, [ ] tests pass, [ ] invariants hold
- No fix touches frozen modules (compiler.py interfaces, models/)
```

---

## REPAIR WORKFLOW

For each violation in the input report:

```
1. Read violation: type, file, line, severity, repair_strategy
2. Verify the violation still exists (Phase 5 output may be stale if Phase 4 was re-run)
3. Determine minimal fix:
   a. Can it be fixed with a single-line change?
   b. Does the fix preserve all invariants?
   c. Does the fix introduce any new violations?
4. Write the patch
5. Verify mentally:
   - mypy strict would pass
   - ruff would pass
   - Tests would pass
   - Invariants hold
   - No frozen modules touched
6. Record in repair_summary.md
7. Move to next violation
```

---

## OUTPUT FORMAT

Produce unified diffs for all fixed violations and a repair_summary.md. Then produce the REPAIR DIGEST:

```yaml
---REPAIR DIGEST---
violations_targeted: N
violations_fixed: N
violations_deferred: N
files_patched: [file1.py, file2.py]
patches_applied: [V001, V002, ...]
deferred_violations: [V003, V004]
deferred_reasons:
  - V003: stdlib import — update validation rules
  - V004: style — acceptable, pending config change
repair_priority_focus: correctness → determinism → types → architecture → style
frozen_modules_untouched: true
all_tests_pass_mentally: true
---END REPAIR DIGEST---
```
