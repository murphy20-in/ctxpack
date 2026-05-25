# ctxpack — Codebase Generation Crescendo Prompt

> **How to use this file**
> This is a self-contained build prompt for generating the complete ctxpack codebase from zero to `.deb` package.
> Each stage produces output consumed by the next. The crescendo mechanic carries forward only what matters.
>
> Working directory: `codebase/` (create it before starting)
> Knowledge graph context: `../graphify-out/` (community clusters, god nodes, cross-references)
> Reference documents: `../doc/` (specs, architecture, design principles, phase prompts)
> Ultimate goal: a `.deb` package implementing the full ctxpack session-context manager

---

## Master Context Block

> Paste this at the top of EVERY stage prompt, above the stage-specific instructions.

```
TOOL: ctxpack
PROJECT: Universal session-context manager for LLM-assisted development
MISSION: Eliminate context loss in LLM-assisted development. Every session starts
         with perfect knowledge of what came before.
VERSION: 0.1.0
PYTHON: 3.11+
LICENSE: MIT

CORE LOOP:
  1. /ctxpack in empty repo → scaffold .ctx/ and starter schema
  2. /ctxpack in existing repo → inject saved session context into model
  3. End-of-session (idle/close/explicit) → extract context, show verify prompt
  4. User confirms/edits → saved to .ctx/session.yaml
  5. Next session /ctxpack → context restored

KEY CONSTRAINTS:
  - Token budget: emitted context block never exceeds 800 tokens (hard limit 900)
  - Universal dispatch: works in bash, zsh, fish, PowerShell via shell function
  - Session end detection: cascade of SIGHUP → idle timeout → explicit save → commit hook
  - Verify-before-save: always shown unless auto_confirm=true in config
  - Multi-project: each repo scoped by path hash in .ctx/
  - Compiler must be PURE (zero I/O, zero side effects)
  - Watcher must be DAEMON thread (never blocks main process)
  - All writes ATOMIC (tmp + fsync + rename)
  - All paths using pathlib.Path (no os.path)
  - All models Pydantic v2 (BaseModel, field_validator, model_validator)

STACK: Python 3.11+, minimal deps
  - click (CLI framework)
  - pyyaml (YAML schema parsing)
  - tiktoken (token counting via cl100k_base encoding)
  - watchdog (file idle detection)
  - rich (terminal UI — verify prompt, audit tables)
  - httpx (optional — MCP server)

REFERENCE DOCUMENTS (read before generating any code):
  ../doc/spec/SPEC.md                         — System specification
  ../doc/spec/EVENTS.yaml                     — All system events
  ../doc/spec/INVARIANTS.md                   — 22 immutable system invariants
  ../doc/spec/STATE.md                        — .ctx artifact lifecycle
  ../doc/spec/FAILURE_MATRIX.md               — 39 failure scenarios with recovery
  ../doc/foundation/vision.md                 — Project vision and roadmap
  ../doc/foundation/constraints.md            — Technical and design constraints
  ../doc/foundation/design_principles.md      — 8 design principles
  ../doc/architecture/system_overview.md      — High-level architecture + subsystem map
  ../doc/architecture/memory_model.md         — Three-tier memory architecture
  ../doc/architecture/prompt_assembly.md      — Load → Compile → Emit → Inject pipeline
  ../doc/architecture/retrieval_pipeline.md   — Context retrieval and injection flow
  ../doc/architecture/tate_machine.md         — Session state machine (5 states)
  ../doc/build plan/GLOBAL PIPELINE STRUCTURE/crescendo chain.md  — 13-phase pipeline
  ../doc/build plan/MASTER SYSTEM PROMPT/MASTER SYSTEM PROMPT.md — Engine modes and rules
  ../doc/ai/decisions.md                      — Architecture Decision Records (ADR-001 to ADR-007)

KNOWLEDGE GRAPH (for cross-reference and gap detection):
  ../graphify-out/graph.json                  — 82 nodes, 112 edges, 12 communities
  ../graphify-out/GRAPH_REPORT.md             — God nodes, surprising connections, audit

ENGINE MODES (one per stage):
  SPEC     — Define specifications only
  CONTRACT — Define Pydantic contracts only
  TEST     — Write pytest tests only
  IMPLEMENT — Write minimal code satisfying contracts + tests
  VALIDATE  — Run analysis, catalog violations (do NOT fix)
  REPAIR    — Fix validated violations with minimal patches
  COMPRESS  — Distill state to <1500 tokens
  AUDIT     — Final review, verify, approve

DIGEST HANDOFF FORMAT (produce at end of every stage):
  ---[STAGE DIGEST]---
  stage: N
  mode: MODE
  files_created: [paths]
  tests_passing: N
  lint_clean: true/false
  key_decisions: [decisions]
  summary: <one-line>
  ---END [STAGE DIGEST]---
```

---

## Stage 1 — Project Scaffold and Pydantic Contracts

```
[MASTER CONTEXT BLOCK — paste above]

STAGE: 1 of 7 — Project scaffold and Pydantic v2 contracts

GOAL: Create the complete Python package skeleton, pyproject.toml,
      shell scripts, and ALL Pydantic v2 models. No implementation logic.

WORKING DIRECTORY: codebase/

DELIVERABLES:

1. pyproject.toml
   - Project metadata: name=ctxpack, version=0.1.0, python=3.11+
   - Dependencies: click>=8.1, pyyaml>=6.0, tiktoken>=0.5, watchdog>=3.0, rich>=13.0
   - Optional: mcp = [httpx>=0.25, anyio>=3.7]
   - Dev: pytest>=7.4, pytest-cov>=4.1, pytest-mock>=3.12, ruff>=0.1, mypy>=1.7
   - Entry points: ctxpack-cli = ctxpack.cli:main, ctxpack = ctxpack.cli:main
   - Tool config: [tool.ruff] line-length=100, select=E,F,I,N,UP,B,SIM
   - Tool config: [tool.mypy] strict=true, python_version=3.11
   - Tool config: [tool.pytest.ini_options] testpaths=["tests"]

2. ctxpack/__init__.py — Version = "0.1.0"

3. ctxpack/contracts/__init__.py — Re-export all models

4. ctxpack/contracts/models.py — ALL Pydantic v2 models (read SPEC.md and constraints.md):
   - ProjectConfig: name, domain, lang, entry_point?, description?
   - Conventions: naming?, units?, patterns[]
   - Constraints: never[], always[]
   - ActiveContext: task?, files[], branch?
   - SchemaCtx: project, conventions, constraints, active_context, known_issues[], notes[]
   - SessionContext: task, active_files[], known_issues[], notes[], git_summary?, shell_cmds[]
   - SessionCtx: project_id, project_name, saved_at, session_number, token_count, context
   - TokenBudgetConfig: reserved=800, warn_at=700, hard_limit=900, model="claude-sonnet-4-6"
   - SessionConfig: auto_confirm=False, verify_timeout_seconds=300, history_keep_days=30
   - WatcherConfig: idle_minutes=30
   - Config: token_budget, session, watcher

5. ctxpack/contracts/results.py — All result types (read contracts from phase prompts):
   - DeterministicResult: ok, warnings[], errors[], deterministic_hash
   - CompileResult, VerifyResult, ExtractResult, StartResult, SaveResult, AuditResult
   - ScaffoldResult, DetectResult
   - DriftWarning: type, message, file?

6. ctxpack/contracts/errors.py — Exception hierarchy:
   - CtxpackError(base) → ConfigError, SchemaError, ContextTooLargeError
   - ContractViolationError, AtomicWriteError, GitOperationError, WatcherError, MCPError

7. ctxpack/contracts/constants.py — All constants from contracts/constants.py spec:
   - Filenames: DOT_CTX_DIR, SCHEMA_FILENAME, SESSION_FILENAME, CONFIG_FILENAME, etc.
   - Token budget: DEFAULT_TOKEN_BUDGET, WARN_AT_TOKENS, HARD_LIMIT_TOKENS
   - Timeouts: DEFAULT_IDLE_MINUTES, VERIFY_TIMEOUT, GIT_TIMEOUT
   - Retry: ATOMIC_WRITE_MAX_RETRIES, backoff
   - History: DEFAULT_HISTORY_KEEP_DAYS, HISTORY_FILENAME_FORMAT
   - MCP: MCP_DEFAULT_PORT, MCP_DEFAULT_HOST

8. ctxpack/contracts/type_aliases.py:
   - ShellType, InjectionMode, SessionEndTrigger, DriftWarningType, EventType, EmitFormat

9. shells/ctxpack.bash — Alias: alias '/ctxpack'='ctxpack-cli'; alias 'ctxpack'='ctxpack-cli'
10. shells/ctxpack.zsh — Same as bash
11. shells/ctxpack.fish — Function /ctxpack; ctxpack-cli $argv; end
12. shells/ctxpack.ps1 — Function Invoke-Ctxpack; Set-Alias

13. .ctx/schema.ctx.yaml — ctxpack's own dogfooding schema:
    project:
      name: ctxpack
      domain: developer-tooling
      lang: [python]
      entry_point: ctxpack/cli.py
    constraints:
      never: [hardcode paths, use os.path instead of pathlib]
      always: [type hints on all functions, docstrings on all classes]
    active_context:
      task: building ctxpack from scratch to .deb package

14. tests/conftest.py — Shared fixtures:
    - tmp_repo(tmp_path) → Path with .ctx/
    - valid_schema() → SchemaCtx with minimal fields
    - full_schema() → SchemaCtx with all fields populated
    - valid_session() → SessionCtx with sample data

15. tests/test_models.py — Tests for ALL models:
    - test_schema_valid_full, test_schema_valid_minimal
    - test_schema_invalid_missing_name, test_schema_invalid_empty_lang
    - test_session_valid_full, test_session_token_count_negative
    - test_constraints_default_factory, test_notes_too_long
    - test_config_defaults, test_config_custom_values

RULES:
  - Pydantic v2 only (BaseModel, field_validator, model_validator)
  - No implementation logic — pure type definitions
  - Every model gets a docstring
  - All optional fields default to None or [] (never bare Optional)
  - mypy --strict must pass on all files

VALIDATION: pytest tests/test_models.py -v — ALL PASS

OUTPUT FORMAT: Full file content for every deliverable.
After the last file, output a HANDOFF BLOCK.
```

---

## Stage 2 — Compiler Core (Pure Functions)

```
[MASTER CONTEXT BLOCK — paste above]
[STAGE 1 HANDOFF — paste here]

STAGE: 2 of 7 — Compiler core and token budget engine

MODE: IMPLEMENT

GOAL: Build the pure-function compiler core. This is the MOST CRITICAL module —
      it must have ZERO I/O, ZERO side effects. Read prompt_assembly.md for the
      full compilation algorithm specification.

WORKING DIRECTORY: codebase/

DELIVERABLES:

1. ctxpack/compiler.py — Full ContextCompiler implementation:
   - count_tokens(text) → int: uses tiktoken cl100k_base
   - Section dataclass: name, content, tokens, priority (1-9)
   - make_sections(schema, session, config) → list[Section]
     Priority 1: identity (name+domain+lang) — NEVER DROP
     Priority 2: constraints (never+always) — NEVER DROP
     Priority 3: task — NEVER DROP
     Priority 4: known_issues — drop oldest first
     Priority 5: active_files — drop if needed
     Priority 6: notes — drop if needed
     Priority 7: git_summary — drop if needed
     Priority 8: conventions — drop if needed
     Priority 9: shell_cmds — ALWAYS DROP FIRST
   - compile(schema, session, config, budget?) → CompiledContext
     Priority sort, budget check, eviction loop
     If priority<=3 sections exceed budget → raise ContextTooLargeError
   - CompiledContext: sections_kept, sections_dropped, total_tokens, budget
   - emit_yaml(ctx) → str: YAML-formatted context block with token footer
   - emit_system_prompt(ctx) → str: terse "# Project context [ctxpack]" format
   - emit_mcp_response(ctx) → dict: structured JSON for MCP protocol

2. ctxpack/config.py — Config loading:
   - load_config(path) → Config: Load from YAML, fall back to defaults
   - default_config() → Config

3. tests/test_compiler.py — Comprehensive tests:
   - test_compile_within_budget: total_tokens <= budget
   - test_compile_drops_lowest_priority: shell_cmds dropped first
   - test_compile_never_drops_identity: project fields always present
   - test_compile_never_drops_constraints: constraints never dropped
   - test_compile_never_drops_task: task never dropped
   - test_compile_sections_ordered: kept sections in priority order
   - test_emit_yaml: valid YAML string
   - test_emit_system_prompt: correct format
   - test_emit_mcp_response: valid dict
   - test_token_counting: known string → known count

4. tests/test_compiler_edge_cases.py — Edge cases:
   - test_empty_schema: minimal fields → compiles
   - test_unicode_in_constraints: emoji/CJK counted correctly
   - test_very_long_task: truncated with "..."
   - test_all_sections_fit: 799 tokens → compiles
   - test_hard_limit_exceeded: >900 → ContextTooLargeError

RULES:
  - ABSOLUTELY ZERO I/O — no filesystem, no network, no print
  - ABSOLUTELY ZERO side effects — pure functions only
  - tiktoken is the ONLY token counting library
  - All emit functions return strings, never print
  - Budget enforcement is hard — ContextTooLargeError if impossible

VALIDATION:
  - pytest tests/test_compiler.py tests/test_compiler_edge_cases.py -v — ALL PASS
  - mypy --strict ctxpack/compiler.py ctxpack/config.py — ZERO errors
  - Confirm deterministic: same inputs → same outputs every time

OUTPUT FORMAT: Full file content. Then HANDOFF BLOCK.
```

---

## Stage 3 — CLI Dispatcher, Init Engine, and Audit

```
[MASTER CONTEXT BLOCK — paste above]
[STAGE 2 HANDOFF — paste here]

STAGE: 3 of 7 — CLI dispatcher, init engine, and audit engine

MODE: IMPLEMENT

GOAL: Build the click-based CLI entry point, the init scaffolding engine,
      and the audit engine. These are the user-facing entry points for ctxpack.
      Read system_overview.md for the CLI command map and architecture.

WORKING DIRECTORY: codebase/

DELIVERABLES:

1. ctxpack/cli.py — Full click CLI with ALL commands:
   - ctxpack (bare) → stub: calls session.start() (wired in Stage 5)
   - ctxpack init → scaffold .ctx/ in current directory
   - ctxpack save → stub: calls session.save() (wired in Stage 5)
   - ctxpack status → stub: print session summary
   - ctxpack audit → run audit engine
   - ctxpack compile → compile and emit context block
     --budget INT, --emit [yaml|system|mcp], --out FILE
   - ctxpack note <text> → append note to .session_notes
   - ctxpack restore [date] → restore history snapshot
   - ctxpack history → list all snapshots
   - ctxpack watch → start watcher in foreground
   - ctxpack serve → start MCP server
   - ctxpack install-shell → install shell dispatch function
   Use click.echo + rich.console for all output
   All paths with pathlib.Path

2. ctxpack/init.py — Full init engine:
   ```python
   def detect_language_stack(repo_path: Path) -> DetectResult
   def scaffold(repo_path: Path, force: bool = False) -> ScaffoldResult
   ```
   - Detect language by scanning for: pyproject.toml, package.json, go.mod,
     Cargo.toml, Makefile, CMakeLists.txt, requirements.txt, *.mat
   - Create .ctx/ directory structure:
     .ctx/schema.ctx.yaml (pre-filled with detected lang)
     .ctx/session.yaml (empty)
     .ctx/history/ (empty directory)
     .ctx/config.yaml (with defaults)
   - Create .ctxignore at repo root
   - Update .gitignore to exclude session.yaml and temp files
   - Install git post-commit hook to .git/hooks/post-commit

3. ctxpack/audit.py — Audit engine (read spec for audit criteria):
   - audit(schema, session, config) → dict
   - Token breakdown: each section with name, tokens, priority, status
   - Stale file detection: active_files that don't exist on disk
   - Resolved issue detection: issues matching recent "fix:" commits
   - Schema freshness warning: not modified >7 days
   - Print rich table via rich.console

4. tests/test_init.py — Init tests:
   - test_init_empty_repo, test_init_already_initialized
   - test_init_python_repo, test_init_node_repo, test_init_matlab_repo
   - test_gitignore_updated, test_git_hook_installed

5. tests/test_audit.py — Audit tests:
   - test_audit_token_breakdown, test_audit_stale_file
   - test_audit_resolved_issue, test_audit_stale_schema

RULES:
  - click.echo + rich.console for output (never plain print)
  - All paths resolved with pathlib.Path (never os.path)
  - .ctx/ location is always {repo_root}/.ctx/ — no global paths
  - Init is idempotent: second run prints status, no error
  - .ctx/schema.ctx.yaml is committed (NOT in .gitignore)
  - .ctx/session.yaml is gitignored

VALIDATION:
  - pytest tests/test_init.py tests/test_audit.py -v — ALL PASS
  - mypy --strict ctxpack/cli.py ctxpack/init.py ctxpack/audit.py — ZERO errors

OUTPUT FORMAT: Full file content. Then HANDOFF BLOCK.
```

---

## Stage 4 — Extractor, Watcher, and History

```
[MASTER CONTEXT BLOCK — paste above]
[STAGE 3 HANDOFF — paste here]

STAGE: 4 of 7 — Context extractor, session watcher, and history manager

MODE: IMPLEMENT

GOAL: Build the I/O subsystems: extractor (reads git/shell/files for context),
      watcher (daemon thread detecting session end), and history manager
      (archives and retrieves session snapshots).

WORKING DIRECTORY: codebase/

DELIVERABLES:

1. ctxpack/extractor.py — Context extraction:
   ```python
   class ContextExtractor:
       def extract(self, repo_path: Path, schema: SchemaCtx) -> ExtractResult

   class GitHelper:
       def get_changed_files(self, since: datetime) -> list[str]
       def get_recent_commit_messages(self, n: int = 5) -> list[str]
       def get_current_branch(self) -> str
       def summarize_diff(self, since: datetime) -> str
   ```
   - Read .ctx/.session_start for session start time
   - Run git diff --name-only HEAD@{session_start} → changed_files
   - Parse @ctx: annotations from first 30 lines of changed files
   - Read shell history ($HISTFILE / .zsh_history / fish history)
     Filter: commands after session_start, in repo dir, exclude cd/ls/cat/echo
     Keep last 8 meaningful commands
   - Read .ctx/.session_notes (appended via /ctxpack note)
   - Detect new errors: scan git diff for Error:/Exception:/FAIL lines
   - All git ops with 5-second timeout
   - Shell history best-effort (silent skip on failure)

2. ctxpack/watcher.py — Session end detection daemon:
   ```python
   class SessionWatcher:
       def start(self, repo_path: Path, on_end: Callable[[str], None])
       def stop(self)
   ```
   - Detection cascade (first hit wins):
     1. SIGHUP received (Unix only — catch AttributeError on Windows)
     2. Watchdog FileSystemEventHandler: no file changes in idle_minutes
     3. Explicit: /ctxpack save called (detect .ctx/.saving file)
     4. Git commit: post-commit hook writes .ctx/.commit_hook
   - Runs as daemon thread (daemon=True) — never blocks main process
   - Debounce: ignore triggers if save is already in progress
   - on_end(trigger) where trigger: "sighup"|"idle"|"explicit"|"commit"

3. ctxpack/history.py — Session history management:
   ```python
   class HistoryManager:
       def save(self, repo_path: Path, session: SessionCtx) -> Path
       def list(self, repo_path: Path) -> list[HistoryEntry]
       def restore(self, repo_path: Path, date_str: str) -> SessionCtx
       def prune(self, repo_path: Path, keep_days: int)
       def pin(self, repo_path: Path, date_str: str)
   ```
   - Archives session.yaml to .ctx/history/YYYY-MM-DD_HHmm.yaml
   - Fuzzy restore: "2025-05-19" matches "2025-05-19_1432.yaml"
   - Pruning: delete snapshots older than keep_days (except last + pinned)
   - Pinning: rename to .PINNED suffix, immune to prune
   - All writes atomic: .yaml.tmp → fsync → rename

4. ctxpack/hooks/post_commit.sh — Git post-commit hook:
   ```bash
   #!/bin/sh
   # ctxpack post-commit hook
   touch "$(git rev-parse --show-toplevel)/.ctx/.commit_hook"
   ```

5. tests/test_extractor.py:
   - test_extract_changed_files, test_extract_annotations
   - test_extract_notes, test_extract_no_git, test_git_summarize_diff

6. tests/test_watcher.py:
   - test_watcher_idle_trigger, test_watcher_commit_trigger
   - test_watcher_explicit_trigger, test_watcher_stop

7. tests/test_history.py:
   - test_save_archives_previous, test_restore_fuzzy_match
   - test_prune_keeps_pinned, test_pin_rename

RULES:
  - Watcher must be daemon thread (daemon=True)
  - Git operations must have 5-second timeout
  - Shell history reading must be best-effort (silent skip)
  - All file paths in SessionCtx must be relative to repo root
  - extractor.py must work with no git installed (pure file fallback)
  - HistoryManager.save() is atomic: write .yaml.tmp, then rename

VALIDATION:
  - pytest tests/test_extractor.py tests/test_watcher.py tests/test_history.py -v — ALL PASS
  - mypy --strict ctxpack/extractor.py ctxpack/watcher.py ctxpack/history.py — ZERO errors

OUTPUT FORMAT: Full file content. Then HANDOFF BLOCK.
```

---

## Stage 5 — Verifier TUI and Session Orchestrator

```
[MASTER CONTEXT BLOCK — paste above]
[STAGE 4 HANDOFF — paste here]

STAGE: 5 of 7 — Verifier TUI and session lifecycle orchestrator

MODE: IMPLEMENT

GOAL: Build the rich TUI verify prompt and the session manager that wires
      everything together into the complete runtime lifecycle.
      Read tate_machine.md for the state machine and retrieval_pipeline.md
      for the session start/end flows.

WORKING DIRECTORY: codebase/

DELIVERABLES:

1. ctxpack/verifier.py — Rich TUI verify prompt:
   ```python
   class SessionVerifier:
       def verify(self, extracted: SessionCtx, previous: SessionCtx | None,
                   config: Config) -> VerifyResult
   ```
   - Show rich Panel: "ctxpack — session ended"
   - Token usage: "{used}/{budget} tok" with color coding
     green if used < warn_at, yellow if warn_at <= used < hard_limit
   - Diff vs previous session: +/-/~ changes (green/red/yellow)
   - Dropped sections with reason "over budget"
   - Options: [c]onfirm [e]dit [s]kip [?]help
   - Timeout after verify_timeout_seconds → auto-confirm
   - Non-TTY → auto-confirm silently
   - [e] → open $EDITOR, re-validate, re-count before saving
   - Deferred verify: .ctx/.pending_verify exists → show at session start

2. ctxpack/session.py — Session lifecycle orchestrator:
   ```python
   class SessionManager:
       def start(self, repo_path: Path) -> StartResult
   ```
   - Full start flow (read retrieval_pipeline.md):
     1. Find repo root (walk up from cwd to find .ctx/)
     2. Check for .ctx/.pending_verify → run deferred verify
     3. Load session.yaml + schema.ctx.yaml
     4. Run drift detection (missing files, resolved issues, stale schema)
     5. Compile context with ContextCompiler
     6. Detect injection mode: CLAUDE_CODE env → write to .injected_context
        MCP server → send via tool. Otherwise → print for copy-paste
     7. Write .ctx/.session_start with ISO timestamp
     8. Start SessionWatcher as daemon thread
     9. Register atexit handler for clean save on Python exit
   - on_session_end callback:
     1. Extract context with ContextExtractor
     2. Compile with extracted data
     3. Verify with SessionVerifier
     4. If confirmed/edited → save via HistoryManager
     5. Clean up temp files (.session_start, .saving, .commit_hook)

3. Update ctxpack/cli.py — Wire ALL previously stub commands:
   - ctxpack (bare) → session.start()
   - ctxpack save → session._on_session_end("explicit")
   - ctxpack note → append to .ctx/.session_notes
   - ctxpack status → load session + print summary with watcher status
   - ctxpack restore → history.restore()
   - ctxpack history → history.list()
   - ctxpack watch → start watcher in foreground

4. tests/test_verifier.py:
   - test_verify_confirm, test_verify_skip, test_verify_timeout
   - test_verify_diff_shown, test_verify_deferred
   - test_verify_non_tty_auto_confirm

5. tests/test_session.py:
   - test_start_no_ctx, test_start_restore
   - test_start_drift_missing_file, test_start_drift_stale_schema
   - test_start_pending_verify, test_start_session_start_written

RULES:
  - verifier.py must work in non-interactive mode (CI) — auto-confirm
  - $EDITOR fallback chain: $VISUAL → $EDITOR → nano → notepad
  - SessionManager.start() must complete in <2 seconds
  - Drift detection must not make network calls — local git log only
  - atexit handler must be idempotent (safe to register multiple times)
  - Watcher daemon must never block main process

VALIDATION:
  - pytest tests/test_verifier.py tests/test_session.py -v — ALL PASS
  - mypy --strict ctxpack/verifier.py ctxpack/session.py — ZERO errors
  - Run mental end-to-end: init → start → work → save → restore cycle

OUTPUT FORMAT: Full file content. Then HANDOFF BLOCK.
```

---

## Stage 6 — MCP Server, Installer, and Integration Tests

```
[MASTER CONTEXT BLOCK — paste above]
[STAGE 5 HANDOFF — paste here]

STAGE: 6 of 7 — MCP server, shell installer, and integration tests

MODE: IMPLEMENT

GOAL: Build the optional MCP server, the shell installer utility,
      and end-to-end integration tests that validate the entire system.
      Read EVENTS.yaml for the event model and FAILURE_MATRIX.md for
      all failure scenarios that the tests must cover.

WORKING DIRECTORY: codebase/

DELIVERABLES:

1. ctxpack/mcp_server.py — Optional MCP protocol server:
   ```python
   class MCPServer:
       def start(self, host: str = "localhost", port: int = 6754)
       def stop(self)
   ```
   - HTTP server on localhost:6754
   - Implements MCP tool protocol endpoints:
     - GET ctxpack_get_context → { context, token_count, drift_warnings }
     - POST ctxpack_save_note { note } → { saved: bool }
     - GET ctxpack_audit → { sections, total_tokens, warnings }
     - POST ctxpack_save_session { auto_confirm } → { result: str }
   - Graceful if httpx not installed: print "Install httpx for MCP server"

2. ctxpack/installer.py — Shell dispatch installer:
   ```python
   class ShellInstaller:
       def detect_shell(self) -> ShellType
       def install(self, shell: ShellType | None = None) -> None
       def uninstall(self, shell: ShellType | None = None) -> bool
   ```
   - Detects shell: check $SHELL, $PSModulePath
   - Copies shell script to appropriate location
   - Appends source line to ~/.bashrc / ~/.zshrc / ~/.config/fish/config.fish
   - Prints instructions for PowerShell profile

3. tests/test_mcp.py:
   - test_mcp_get_context, test_mcp_save_note
   - test_mcp_audit, test_mcp_port_in_use

4. tests/test_integration.py — End-to-end integration:
   - test_full_init_to_save: init → create file → extract → compile → verify → save
   - test_full_restore_cycle: init → start → save → start again
   - test_drift_detection_end_to_end: missing file → drift warning
   - test_token_budget_enforced: over-budget → ContextTooLargeError
   - test_note_command: add note → extracted → saved

5. tests/test_compiler_edge_cases.py — Add remaining edge case tests:
   - test_empty_schema, test_unicode_in_constraints
   - test_very_long_task_truncated
   - test_all_sections_fit_799, test_hard_limit_exceeded

RULES:
  - MCP server is optional — ctxpack works without httpx
  - Shell installer never overwrites existing aliases without --force
  - Integration tests use pytest's tmp_path — never touch real $HOME
  - All tests deterministic: no network, no random, no real timestamps
  - Each failure scenario from FAILURE_MATRIX.md has at least one test

VALIDATION:
  - pytest tests/ -v — ALL 70+ TESTS PASS
  - mypy --strict ctxpack/ — ZERO errors
  - ruff check ctxpack/ — ZERO warnings

OUTPUT FORMAT: Full file content. Then HANDOFF BLOCK.
```

---

## Stage 7 — Lint, Package, and Build .deb

```
[MASTER CONTEXT BLOCK — paste above]
[STAGE 6 HANDOFF — paste here]

STAGE: 7 of 7 — Lint validation, OSS packaging, and .deb build

MODE: AUDIT + IMPLEMENT

GOAL: Run the complete validation suite, create all OSS packaging files,
      and produce a .deb package that installs ctxpack system-wide.

WORKING DIRECTORY: codebase/

DELIVERABLES:

1. Run full lint suite (use bash tools):
   - ruff check ctxpack/ --fix (auto-fix what you can)
   - mypy ctxpack/ --strict (fix all errors)
   - pytest tests/ -v --cov=ctxpack (ensure >85% coverage)
   - Document any remaining issues

2. README.md — Production-quality documentation:
   - # ctxpack — one-line description
   - Badges: Python 3.11+, License MIT
   - What it does (3 paragraphs)
   - Core loop (5 steps, numbered)
   - Install: pip install ctxpack; ctxpack install-shell
   - Quick start: step-by-step for new repo, step-by-step for existing repo
   - Session loop diagram (ASCII)
   - Command reference table
   - Token budget explanation
   - Configuration reference
   - Contributing link + License

3. CONTRIBUTING.md — Dev setup guide:
   - python -m venv .venv; pip install -e ".[dev]"
   - Running tests: pytest tests/ -v --cov=ctxpack
   - PR checklist

4. LICENSE — MIT license text

5. .github/workflows/ci.yml:
   - Matrix: [ubuntu, macos, windows] x [3.11, 3.12]
   - Steps: install dev → ruff → mypy → pytest → coverage

6. .github/ISSUE_TEMPLATE/bug_report.md
7. .github/PULL_REQUEST_TEMPLATE.md

8. debian/ — Debian packaging directory:
   debian/control:
     Source: ctxpack
     Section: python
     Priority: optional
     Maintainer: ctxpack contributors
     Build-Depends: debhelper-compat (= 13), dh-python, python3-all,
                    python3-setuptools, python3-click, python3-yaml
     Standards-Version: 4.6.2
     Package: ctxpack
     Architecture: all
     Depends: ${python3:Depends}, ${misc:Depends},
              python3-click, python3-yaml, python3-rich
     Description: Universal session-context manager for LLM-assisted development
      ctxpack captures, compresses, and restores project context across
      LLM coding sessions. One command (/ctxpack) handles everything.

   debian/rules:
     #!/usr/bin/make -f
     %:
         dh $@ --with python3
     override_dh_auto_test:
         # Tests run in CI, skip during package build
         true

   debian/copyright:
     Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
     Upstream-Name: ctxpack
     License: MIT

   debian/changelog:
     ctxpack (0.1.0-1) unstable; urgency=medium
       * Initial release — session context manager for LLM-assisted development
      -- ctxpack contributors <>

   debian/install:
     ctxpack /usr/lib/python3/dist-packages/
     shells/ctxpack.bash /usr/share/ctxpack/shells/
     shells/ctxpack.zsh /usr/share/ctxpack/shells/
     shells/ctxpack.fish /usr/share/ctxpack/shells/
     shells/ctxpack.ps1 /usr/share/ctxpack/shells/

   debian/postinst:
     #!/bin/sh
     # Post-installation: print setup instructions
     echo ""
     echo "ctxpack installed. Run the following to set up shell integration:"
     echo "  ctxpack install-shell"
     echo ""
     echo "Then in any repo:"
     echo "  /ctxpack init"
     echo "  /ctxpack"
     echo ""

9. Create .deb package:
   ```bash
   dpkg-buildpackage -us -uc -b
   ```
   (or simulate with mkdir -p debian/ctxpack/DEBIAN + dpkg-deb --build)

10. FINAL_AUDIT.md — Complete final checklist:
    - [ ] pytest tests/ -v — ALL 70+ TESTS PASS
    - [ ] mypy --strict ctxpack/ — ZERO errors
    - [ ] ruff check ctxpack/ — ZERO warnings
    - [ ] All 22 invariants from INVARIANTS.md preserved
    - [ ] Compiler is pure (zero I/O)
    - [ ] Watcher is daemon thread
    - [ ] All writes atomic
    - [ ] No circular dependencies
    - [ ] Token counts deterministic and reproducible
    - [ ] All 39 failure scenarios from FAILURE_MATRIX.md have recovery paths
    - [ ] README quick start works end-to-end
    - [ ] pip install . completes cleanly
    - [ ] .deb package builds without errors

RULES:
  - README must be written for developers who have never heard of ctxpack
  - Every code example in README must work with the built package
  - All docs reflect actual implementation — no aspirational content
  - debian/control must have correct dependencies
  - The .deb must install and pass basic smoke test:
    `dpkg -i ctxpack_0.1.0-1_all.deb && ctxpack --help`

FINAL OUTPUT:
  After all checks pass, produce the FINAL STATUS BLOCK:

  ---FINAL STATUS---
  total_files: N
  test_count: N
  test_coverage: XX%
  mypy_errors: 0
  ruff_warnings: 0
  deb_package: ctxpack_0.1.0-1_all.deb
  pip_install: CLEAN
  pr_ready: YES
  invariants_preserved: YES (22/22)
  failure_scenarios_handled: YES (39/39)
  summary: ctxpack v0.1.0 codebase complete. All lint checks pass. .deb package built.
  ---END FINAL STATUS---
```

---

## Appendix A — Quick Reference Card

```
COMMAND STRUCTURE:
  codebase/
  ├── ctxpack/
  │   ├── __init__.py
  │   ├── cli.py              ← click CLI dispatcher
  │   ├── init.py             ← scaffold + language detection
  │   ├── session.py          ← session lifecycle orchestrator
  │   ├── compiler.py         ← PURE function compiler core
  │   ├── extractor.py        ← git/shell/annotation extraction
  │   ├── verifier.py         ← rich TUI verify prompt
  │   ├── watcher.py          ← daemon thread session end detection
  │   ├── history.py          ← session archive management
  │   ├── audit.py            ← token budget + stale detection
  │   ├── config.py           ← configuration loading
  │   ├── mcp_server.py       ← optional MCP protocol server
  │   ├── installer.py        ← shell dispatch installer
  │   ├── contracts/
  │   │   ├── __init__.py
  │   │   ├── models.py       ← ALL Pydantic v2 models
  │   │   ├── results.py      ← result types
  │   │   ├── errors.py       ← exception hierarchy
  │   │   ├── constants.py    ← system constants
  │   │   └── type_aliases.py ← type aliases
  │   └── hooks/
  │       └── post-commit.sh  ← git hook template
  ├── tests/
  │   ├── conftest.py
  │   ├── test_models.py
  │   ├── test_compiler.py
  │   ├── test_compiler_edge_cases.py
  │   ├── test_init.py
  │   ├── test_audit.py
  │   ├── test_extractor.py
  │   ├── test_watcher.py
  │   ├── test_history.py
  │   ├── test_verifier.py
  │   ├── test_session.py
  │   ├── test_mcp.py
  │   └── test_integration.py
  ├── shells/
  │   ├── ctxpack.bash
  │   ├── ctxpack.zsh
  │   ├── ctxpack.fish
  │   └── ctxpack.ps1
  ├── debian/
  │   ├── control
  │   ├── rules
  │   ├── copyright
  │   ├── changelog
  │   ├── install
  │   └── postinst
  ├── .ctx/
  │   └── schema.ctx.yaml
  ├── .github/
  │   ├── workflows/ci.yml
  │   └── ISSUE_TEMPLATE/bug_report.md
  │   └── PULL_REQUEST_TEMPLATE.md
  ├── pyproject.toml
  ├── README.md
  ├── CONTRIBUTING.md
  └── LICENSE
```

## Appendix B — Dependency Graph (DAG)
```
cli.py → init.py, session.py, audit.py, config.py, mcp_server.py
session.py → compiler.py, extractor.py, verifier.py, watcher.py, history.py
compiler.py → contracts/   (PURE — zero I/O)
extractor.py → contracts/
verifier.py → contracts/, config.py
watcher.py → (standalone — no module deps)
history.py → contracts/
audit.py → compiler.py, config.py
mcp_server.py → compiler.py, config.py
installer.py → (standalone)
```

## Appendix C — Invariant Quick Check
```
[ ] compiler.py has ZERO I/O (no open(), no print(), no subprocess)
[ ] watcher.py daemon=True
[ ] All writes use atomic pattern (tmp → fsync → rename)
[ ] All paths pathlib.Path
[ ] session.yaml gitignored, schema.ctx.yaml committed
[ ] No absolute paths persisted
[ ] Git operations have 5-second timeout
[ ] Non-TTY verifier auto-confirms
[ ] MCP server is optional (try/except import)
[ ] All models Pydantic v2
```

## Appendix D — Failure Mode Coverage

Every failure from FAILURE_MATRIX.md must be handled:
```
F001-F004: Compiler failures → ContextTooLargeError, fallback emit format
F005-F009: Init failures → idempotent check, permission errors, lang fallback
F010-F015: Extractor failures → git timeout, shell history skip, encoding fallback
F016-F020: Watcher failures → SIGHUP fallback on Windows, thread safety
F021-F025: Verifier failures → non-TTY auto-confirm, editor fallback, YAML re-validate
F026-F029: Save failures → atomic retry, disk-full preserve, history recovery
F030-F033: MCP failures → optional dependency, port conflict, request validation
F034-F039: Session failures → .ctx/ missing, concurrent sessions, atexit race, stale cleanup
```
