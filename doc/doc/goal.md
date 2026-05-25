# ctxpack Market-Ready Goal

## Purpose

This file defines a finished-product goal for ctxpack written from the perspective of a tool that is already in production, installed across many teams, and trusted by a large user base. It is intended to be used with Claude Code's `/goal` command or as a durable product acceptance target for autonomous implementation work.

The shape of this goal follows Claude Code's `/goal` behavior: the evaluator only sees what the working agent has surfaced in the conversation. For that reason, every completion condition below requires the agent to run checks and report the evidence directly.

## Pasteable Claude `/goal`

```text
/goal ctxpack is production-ready as a widely adopted session-context manager for LLM-assisted development: every documented CLI command works end to end in a clean repo, context restore/save/history/audit/compile/watch/MCP/shell-install flows are covered by tests or smoke checks, deterministic token budgeting never exceeds the configured hard limit, all writes are atomic, no secrets or absolute paths are persisted, existing user data and schema compatibility are preserved, cross-platform behavior is represented for Linux/macOS/Windows shell integrations, docs describe install/use/recovery clearly, packaging artifacts install successfully in an isolated environment, and the agent proves completion by surfacing passing outputs for ruff, mypy, pytest with coverage, package build/install smoke checks, and any manual verification notes; do not modify unrelated files, do not remove user data, and stop with a blocker report if any required check cannot be run.
```

## Product Context

ctxpack is not a prototype in this goal. Treat it as infrastructure that developers already depend on every day to preserve continuity across LLM coding sessions. The product must behave as if a breaking regression could interrupt thousands of active work sessions, corrupt shared project memory, or cause teams to lose trust in the tool.

The finished product must keep the core promise:

> A developer can enter any initialized repository, run `ctxpack`, and receive accurate, compact, deterministic project context from previous sessions without re-explaining the project to the LLM.

The user base includes:

- Individual developers using Claude Code, ChatGPT, local agents, and IDE assistants.
- Engineering teams sharing `.ctx/schema.ctx.yaml` through git while keeping personal session state private.
- CI and automation environments that need deterministic context compilation without interactive prompts.
- Enterprise users who require predictable behavior, no telemetry, no secret persistence, clear failure messages, and safe upgrade paths.

## Non-Negotiable Product Outcomes

### 1. First-run experience works

A new user can install ctxpack, enter a repository, run `ctxpack init`, and immediately understand the generated `.ctx/` structure.

Acceptance:

- `ctxpack init` scaffolds `.ctx/schema.ctx.yaml`, `.ctx/config.yaml`, history/session directories as appropriate, and gitignore rules that keep private session state out of git.
- Running init twice is safe and does not overwrite user-authored schema content unless an explicit force option exists and is used.
- Language and project detection produce useful defaults without depending on network access.
- Failure messages explain exactly what path or permission caused the problem.

### 2. Daily session restore is reliable

The main user workflow, `ctxpack`, must restore context fast enough to become habit.

Acceptance:

- In an initialized repository, bare `ctxpack` loads schema, config, and prior session state.
- It emits a context block through the best available channel: Claude Code context file, MCP response, or stdout fallback.
- Session start completes within the documented latency target for normal repository sizes.
- Missing `.ctx/` exits cleanly with guidance to run `ctxpack init`.
- Drift or stale-context warnings are visible but do not block normal work unless a critical invariant is violated.

### 3. Session save never loses user data

When a session ends, ctxpack must extract, verify, and persist state without corrupting existing context.

Acceptance:

- `ctxpack save` performs an explicit end-of-session capture.
- Extracted context includes relevant changed files, notes, known issues, `@ctx:` annotations, and best-effort shell/git signals.
- Interactive terminals show a verification flow before saving.
- Non-TTY environments auto-confirm according to configuration and record that behavior.
- All writes use an atomic tmp/fsync/rename pattern or an equivalent platform-safe implementation.
- Disk-full, file-lock, invalid YAML, and timeout cases preserve recoverable data instead of overwriting known-good state.

### 4. Context compilation is deterministic

The compiler is the product's trust boundary. It must be pure, reproducible, and bounded.

Acceptance:

- Identical schema, session, config, and repo-derived inputs produce identical compiled output.
- Token counting uses the documented encoding consistently.
- The default reserved budget is respected and the hard limit is never exceeded.
- Priority levels are stable: identity, constraints, and active task are never dropped; low-signal sections are evicted first.
- Every emitted format includes token count metadata.
- Compiler code performs no filesystem, subprocess, network, clock, or environment I/O.

### 5. History and restore are safe at scale

Users with months of sessions must be able to inspect, prune, and restore history without surprises.

Acceptance:

- `ctxpack history` lists snapshots in a deterministic order with enough metadata to choose one.
- `ctxpack restore [date]` supports documented date/fuzzy behavior and refuses ambiguous destructive restores without clear messaging.
- Pruning follows retention config and never deletes the last remaining snapshot.
- Pinned snapshots are preserved.
- Restore operations keep a recoverable backup of the replaced state.

### 6. Audit output gives operational confidence

Teams must be able to diagnose why a context block looks the way it does.

Acceptance:

- `ctxpack audit` reports token usage by section, dropped sections, warnings, stale context, resolved issues, and schema health.
- Audit output is useful in terminals and automation logs.
- Critical audit failures map to documented failure modes and actionable fixes.
- Audit does not mutate project state.

### 7. Shell and platform integrations are dependable

ctxpack must behave consistently across the platforms it claims to support.

Acceptance:

- Shell dispatch/install behavior exists for bash, zsh, fish, and PowerShell.
- Linux and macOS support signal/file-watch behavior as documented.
- Windows avoids Unix-only assumptions and handles file locking/path semantics correctly.
- Persisted paths are repo-relative and use `pathlib.Path` internally.
- Line endings are correct for generated shell files and config files.

### 8. Optional MCP support enhances but never blocks core use

MCP is an integration layer, not a hard dependency.

Acceptance:

- `ctxpack serve` exposes documented tools such as context retrieval, note save, audit, and session save.
- If optional dependencies are missing, ctxpack explains how to install MCP support and the core CLI still works.
- Malformed requests return structured errors without crashing the process.
- The server is localhost-oriented by default and does not send telemetry.

### 9. Packaging is installable and upgrade-safe

The product must install cleanly for new users and upgrade cleanly for existing users.

Acceptance:

- Python package metadata, entry points, dependencies, optional extras, license, and README are complete.
- Wheel/sdist builds succeed.
- Debian packaging, if present, installs the CLI and shell assets in expected locations.
- Install/uninstall scripts do not delete user `.ctx/` data.
- Upgrades preserve existing `schema.ctx.yaml`, config, session history, and user notes.

### 10. Documentation supports a large user base

Documentation must reduce support load.

Acceptance:

- README explains what ctxpack does, why it exists, install steps, first-run flow, command reference, configuration, token budget, troubleshooting, and privacy model.
- Docs describe the `.ctx/` file contract: what should be committed, what must remain private, and how teams share schema safely.
- Failure modes are documented with recovery steps.
- Advanced docs cover MCP, shell installation, history restore, audit, and non-interactive usage.
- Examples are realistic and do not imply network access or telemetry.

## Quality Gates

The goal is not complete until the agent has run or explicitly accounted for the following checks and surfaced their results:

```bash
ruff check ctxpack tests
mypy ctxpack --strict
pytest tests -v --cov=ctxpack
python -m build
python -m pip install --force-reinstall dist/*.whl
ctxpack --help
ctxpack init
ctxpack compile
ctxpack audit
ctxpack save
```

If Debian packaging is in scope for the current work, also run or account for:

```bash
./build-deb.sh
dpkg -I debian/*.deb
dpkg -c debian/*.deb
```

Checks may be adapted to the repository's actual command names, but the final report must state the exact commands used and whether each passed, failed, or was skipped.

## Production Reliability Requirements

For a product with a large user base, "works on my machine" is not enough. The implementation must preserve these reliability properties:

- Backward compatibility for existing `.ctx/schema.ctx.yaml` and `.ctx/config.yaml` files.
- No silent data loss in session, history, or pending verification files.
- No accidental persistence of secrets, credentials, API keys, absolute paths, or machine-local cache paths.
- No network calls in core flows.
- Clear error messages for permissions, invalid YAML, missing git, missing optional dependencies, and unsupported shell environments.
- Deterministic behavior in CI and non-TTY contexts.
- Graceful degradation when git, shell history, file watching, or MCP support is unavailable.
- Tests for the dangerous paths: atomic write failure, token overflow, invalid schema, concurrent save, restore/prune, and optional dependency absence.

## Behavioral Boundaries

ctxpack must remain focused. Do not turn it into:

- A build system.
- A package manager.
- A CI/CD platform.
- An IDE.
- A general knowledge base.
- A telemetry or analytics platform.
- A replacement for git.

Any new feature should be rejected or deferred if it weakens the core session-context loop, adds network dependence to core behavior, stores private data unsafely, or makes deterministic context compilation harder to reason about.

## Definition of Done

The goal is achieved when a reviewer can say all of the following based on surfaced evidence:

- A clean install can initialize a repo, compile context, save a session, inspect audit output, list history, and restore a snapshot.
- The compiler is deterministic and enforces token limits.
- User data is protected during save, restore, prune, install, uninstall, and upgrade flows.
- The supported CLI surface is documented and covered by tests or smoke checks.
- Optional integrations fail gracefully when unavailable.
- Packaging artifacts install and expose the expected command entry points.
- Static analysis, typing, tests, coverage, and build checks have passed or any remaining exceptions are explicitly documented as blockers.

## Suggested Final Report Format

When using the `/goal`, the working agent should finish by reporting:

- Product state: ready, blocked, or partially ready.
- Commands run: exact command, result, and one-line evidence.
- Files changed: paths and purpose.
- Behavior verified: session restore, session save, compile, audit, history, shell/MCP/package paths.
- Risks remaining: any untested platform, skipped command, or known limitation.
- Compatibility notes: whether existing `.ctx/` data is preserved.

The final report should be concrete enough for the `/goal` evaluator to decide that the condition is met without running tools itself.
