# ctxpack — Design Principles

## Principle 1: Determinism Over Cleverness

Every output ctxpack produces must be reproducible. Given the same inputs (schema + session + config + repo state), the compiler must always produce the same context block.

**Implications:**
- No randomness in any core path
- No machine-specific behavior (paths, encoding, timezone)
- All token counting uses the same encoding (tiktoken cl100k_base)
- Priority-based eviction is deterministic — no "best guess" heuristics
- Compiler is pure — same inputs always produce same outputs

> *"A clever heuristic that works 99% of the time is worse than a deterministic algorithm that works 100% of the time."*

---

## Principle 2: Minimum Viable Context

The emitted context block should contain exactly what the LLM needs — nothing more, nothing less. Every token in the context block competes for space in the finite context window.

**Implications:**
- 800-token default budget is a deliberate constraint — it forces prioritization
- 9-level priority eviction system drops lowest-value sections first
- Sections with `priority <= 3` are never dropped — project identity is sacred
- Shell commands are always dropped first — they have the least signal value
- The "can you compress this phase into 200 tokens?" test applies to every digest in the build pipeline

> *"If you can't say it in 200 tokens, you haven't distilled the signal."*

---

## Principle 3: Contracts-First Architecture

Contracts (Pydantic models, type aliases, result types) are defined before any implementation. The contract engine (Phase 2) is explicitly called "the most important phase" in the build plan.

**Implications:**
- All data structures are validated at the boundary by Pydantic v2
- Result types enforce a consistent pattern: `ok: bool` + `warnings` + `errors` + `deterministic_hash`
- No module accesses another module's internal state — only contracts
- Types are the source of truth — documentation references types, not the other way around
- The compiler's `CompiledContext`, `CompileResult`, and section types are defined before compilation logic

> *"The most expensive bug is the one that should have been a type error."*

---

## Principle 4: Fail Gracefully, Never Silently

Every subsystem has a fallback behavior that preserves the core flow. No non-essential subsystem failure should crash the tool or lose data.

**Implications:**
- Git operations have a 5-second timeout — if git hangs, skip git-dependent features
- Shell history is best-effort — if $HISTFILE is unreadable, skip shell commands
- Watcher is a daemon thread — if it crashes, the main process continues
- Verifier auto-confirms in non-TTY mode — CI pipelines are unblocked
- MCP server is optional — `pip install ctxpack` works without httpx
- Atomic writes prevent partial state — either the file is fully written or unchanged

> *"A tool that silently loses data is worse than a tool that doesn't work."*

---

## Principle 5: Human in the Loop, Machine in the Details

ctxpack automates what it can (extraction, compilation, archival) but always asks for confirmation on what matters (session save decisions, schema edits, context content).

**Implications:**
- The verifier TUI always shows what changed before saving
- The user can edit the extracted session before confirming
- Auto-confirm only happens on timeout or in non-TTY mode
- schema.ctx.yaml is never modified by ctxpack (except initial scaffold)
- Config choices (token budget, timeouts) are always overridable by the user

> *"The computer should do the counting. The human should do the choosing."*

---

## Principle 6: Isolated Subsystems

The module dependency graph is a DAG. No circular dependencies. Each subsystem has a clear boundary with documented interfaces.

**Implications:**
- `compiler.py` has zero I/O dependencies — pure functions only
- `watcher.py` is isolated from compiler and verifier logic
- `verifier.py` never mutates compiler state
- `mcp_server.py` is isolated behind an interface layer
- Each module can be tested independently with mocks
- Vertical slices in Phase 8 (building one subsystem at a time) enforce this isolation

> *"A module should be replaceable, not entangled."*

---

## Principle 7: Cross-Platform from Day One

ctxpack claims to work on macOS, Linux, and Windows. Platform-specific code is isolated, not scattered.

**Implications:**
- All paths use `pathlib.Path` — never `os.path.join` or string concatenation
- Shell dispatch has four implementations (bash, zsh, fish, powershell)
- Line endings are handled explicitly (LF for shell scripts, OS-native for config)
- Signal handling varies by platform — SIGHUP is Unix-only
- File locking semantics differ — atomic writes use the platform-safe approach
- Tests run on all three OS in CI (GitHub Actions matrix)

> *"If it doesn't work on Windows, it doesn't work."*

---

## Principle 8: Progressive Enhancement

The tool works at every level of integration. From copy-paste to CLI to MCP to IDE plugin, each mode adds convenience without breaking the core flow.

**Implications:**
- The simplest usage is `/ctxpack` → context block printed → copy-paste into LLM — no dependencies required
- With `ctxpack install-shell` → alias set up → `/ctxpack` works as a command
- With `ctxpack serve` → MCP server starts → IDE integration
- Each level builds on the previous without breaking backward compatibility
- Optional dependencies (`pip install ctxpack[mcp]`) add features without bloating the core install

> *"Start with one command. Grow into an ecosystem."*
