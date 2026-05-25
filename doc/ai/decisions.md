# Architecture Decision Log

## ADR-001: Digests Under 200 Tokens
**Date:** 2026-05-21  
**Context:** Each phase in the crescendo chain produces a digest for the next phase. If digests grow too large, later phases have no room for their own instructions.  
**Decision:** Enforce a hard 200-token limit per digest. This compression discipline forces each phase to distill only high-signal state.  
**Consequences:** Phase 7 (State Compression) becomes a natural extension of this discipline. Phases that cannot summarize in 200 tokens are producing too much noise.

## ADR-002: Engine Mode Isolation
**Date:** 2026-05-21  
**Context:** Each phase operates in exactly one engine mode (SPEC, CONTRACT, TEST, IMPLEMENT, VALIDATE, REPAIR, COMPRESS, AUDIT). Mixing modes within a phase leads to scope creep.  
**Decision:** Strict one-mode-per-phase enforcement. Each mode has a whitelist of allowed actions and a blacklist of forbidden actions, documented in the engine mode reference.  
**Consequences:** Cleaner phase boundaries. Easier to validate that a phase did not overstep. Requires discipline to defer implementation-adjacent work to later phases.

## ADR-003: Spec Immutability
**Date:** 2026-05-21  
**Context:** Phase 0 produces the system specification. If specs change later, the entire chain loses determinism — downstream phases can produce outputs that contradict the original design.  
**Decision:** Phase 0 deliverables (SPEC.md, EVENTS.yaml, INVARIANTS.md, STATE.md, FAILURE_MATRIX.md) are immutable after Phase 0 completes. The only mechanism for spec changes is a full restart from Phase 0.  
**Consequences:** High up-front rigor required in Phase 0. Prevents architectural drift but means spec changes are expensive. Acceptable trade-off for deterministic outputs.

## ADR-004: Pure Compiler Core
**Date:** 2026-05-21  
**Context:** ctxpack's compiler must produce deterministic, reproducible outputs. Any I/O, filesystem access, or network calls introduce nondeterminism.  
**Decision:** The compiler (compiler.py in the 8-stage plan, Phase 4 in the 13-phase plan) is a pure function with zero side effects. All I/O is handled by extractor, watcher, and init modules. The compiler receives data, processes it, and returns strings.  
**Consequences:** Compiler is trivially testable. Token counts are reproducible. The penalty is that all I/O must be completed before the compiler runs.

## ADR-005: Atomic Writes for All Saves
**Date:** 2026-05-21  
**Context:** Session state must survive power loss, crashes, and concurrent access. Partial writes would corrupt session.yaml and lose context.  
**Decision:** All file writes (session.yaml, history entries, config.yaml) use an atomic write pattern: write to `.yaml.tmp` → fsync → rename over target. This guarantees the file is either fully written or unchanged.  
**Consequences:** Slightly slower writes (one extra fsync per save). Elimination of all partial-write corruption scenarios.

## ADR-006: Git-Relative Paths Only
**Date:** 2026-05-21  
**Context:** Absolute paths in session.yaml break portability across machines and team members. A session saved on one developer's machine would be meaningless on another's.  
**Decision:** All file paths in session.yaml and compiled context blocks are relative to the repo root. The repo root is detected by walking up from cwd until `.ctx/` is found.  
**Consequences:** Portable session files. Team members can share schema.ctx.yaml in git. Requires the repo root detection algorithm to be fast (walk up, not scan entire filesystem).

## ADR-007: Priority-Based Token Eviction
**Date:** 2026-05-21  
**Context:** Token budgets are hard limits. When context exceeds the budget, the system must deterministically decide what to drop.  
**Decision:** A 9-level priority system where every section of the compiled context has a numeric priority (1 = never drop, 9 = drop first). Eviction removes the lowest-priority section, checks the budget again, and repeats until under budget. If priority-1 sections alone exceed budget, a ContextTooLargeError is raised.  
**Consequences:** Deterministic budget enforcement. Users understand exactly what gets dropped and why. Requires careful priority assignment during design.
