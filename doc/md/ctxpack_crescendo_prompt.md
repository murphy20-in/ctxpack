# ctxpack — Crescendo Build Prompt Chain
## From zero to PR-ready, stage by stage

---

> **How to use this file**
> Each stage is a self-contained prompt. Paste Stage N into Claude Code (or any frontier
> model with code execution). At the end of each stage the model produces a handoff block
> — a compressed context summary you paste at the top of Stage N+1. This is the "crescendo"
> mechanic: every stage is slightly more complex than the last, and each one carries forward
> only the signal that matters.
>
> Recommended model: Claude Sonnet 4.6 with code execution enabled.
> Working directory: empty folder named `ctxpack/`.
> Estimated total build time: 6–10 focused sessions.

---

## Master context block
> Paste this at the top of EVERY stage prompt, above the stage-specific instructions.

```
TOOL: ctxpack
PURPOSE: A universal session-context manager for LLM-assisted development.
         Users type [/ctxpack] in any shell, IDE terminal, or CLI to initialize,
         save, and restore project context across sessions.

CORE LOOP:
  1. /ctxpack in empty repo → scaffold .ctx/ folder and starter schema
  2. /ctxpack in existing repo → inject saved session.yaml into model system prompt
  3. End-of-session (idle/close/explicit) → extract context, show verify prompt
  4. User confirms/edits → saved to .ctx/session.yaml
  5. Next session /ctxpack → context restored

KEY CONSTRAINTS:
  - Token budget: ctxpack's emitted context block must never exceed configured
    limit (default 800 tokens). Enforced at emit time.
  - Universal dispatch: /ctxpack works in bash, zsh, fish, PowerShell via a
    shell function wrapper (not a binary named with /).
  - Session end detection: cascade of SIGHUP → IDE shutdown event → 30-min
    file idle → explicit /ctxpack save
  - Verify-before-save: always shown unless auto_confirm=true in config
  - Multi-project: each repo scoped by path hash in ~/.ctxpack/projects.json

STACK: Python 3.11+, no heavy deps. Core deps only:
  - click (CLI)
  - pyyaml (schema parsing)
  - tiktoken (token counting)
  - watchdog (file idle detection)
  - rich (terminal UI — verify prompt, audit output)
  - httpx (MCP server, optional)

REPO LAYOUT (target):
  ctxpack/
  ├── ctxpack/
  │   ├── __init__.py
  │   ├── cli.py           ← click entry point, /ctxpack dispatcher
  │   ├── init.py          ← scaffold logic
  │   ├── session.py       ← start/end session logic
  │   ├── extractor.py     ← end-of-session context extraction
  │   ├── compiler.py      ← token-budget compilation + emit
  │   ├── verifier.py      ← rich TUI verify prompt
  │   ├── watcher.py       ← idle/shutdown detection
  │   ├── mcp_server.py    ← optional MCP serve mode
  │   └── models/
  │       ├── schema.py    ← pydantic models for schema.ctx.yaml
  │       └── session.py   ← pydantic models for session.yaml
  ├── tests/
  │   ├── test_compiler.py
  │   ├── test_extractor.py
  │   ├── test_verifier.py
  │   └── fixtures/
  ├── shells/
  │   ├── ctxpack.bash
  │   ├── ctxpack.zsh
  │   ├── ctxpack.fish
  │   └── ctxpack.ps1
  ├── .ctx/                ← example for dogfooding
  │   ├── schema.ctx.yaml
  │   └── session.yaml
  ├── pyproject.toml
  ├── README.md
  └── CONTRIBUTING.md
```

---

## Stage 1 — Scaffold and schema

```
[MASTER CONTEXT BLOCK — paste above]

STAGE: 1 of 8 — Scaffold and schema models

GOAL: Produce a working Python package skeleton with:
  1. pyproject.toml with all deps pinned
  2. ctxpack/__init__.py with version = "0.1.0"
  3. ctxpack/models/schema.py — Pydantic v2 model for schema.ctx.yaml
  4. ctxpack/models/session.py — Pydantic v2 model for session.yaml
  5. .ctx/schema.ctx.yaml — the canonical example file, fully commented
  6. tests/fixtures/schema_valid.yaml — valid fixture
  7. tests/fixtures/schema_invalid.yaml — invalid fixture (missing required fields)
  8. tests/test_models.py — pytest tests for both models, valid + invalid

SCHEMA.CTX.YAML SPEC — model must support all these fields:
  project:
    name: str (required)
    domain: str (required) — e.g. "web-backend", "ml-training", "embedded-systems"
    lang: list[str] (required)
    entry_point: str (optional)
    description: str (optional, max 100 chars)

  conventions:
    naming: str (optional)
    units: str (optional)
    patterns: list[str] (optional)

  constraints:
    never: list[str] (optional) — things the model must never do in this repo
    always: list[str] (optional) — things the model must always do

  active_context:
    task: str (optional) — current focus, 1 sentence
    files: list[str] (optional) — files in active focus
    branch: str (optional)

  known_issues: list[str] (optional)
  notes: list[str] (optional)

SESSION.YAML SPEC — auto-managed, never hand-written:
  project_id: str — sha256[:8] of absolute repo path
  project_name: str
  saved_at: datetime ISO
  session_number: int
  token_count: int
  context:
    task: str
    active_files: list[str]
    known_issues: list[str]
    notes: list[str]
    git_summary: str (optional) — "3 files changed, added RIS normalization fix"
    shell_cmds: list[str] (optional) — last 5 meaningful commands

RULES FOR THIS STAGE:
  - Use Pydantic v2 (model_validator, field_validator)
  - All optional fields default to None or []
  - Write docstrings on every class and field
  - pyproject.toml must use [project.scripts] to register ctxpack-cli = "ctxpack.cli:main"
  - tests must pass with `pytest tests/test_models.py -v`
  - Do NOT write cli.py yet — that is Stage 2

OUTPUT FORMAT:
  Produce all files with full content. After the last file, output a
  HANDOFF BLOCK in this exact format:

  ---HANDOFF---
  stage_completed: 1
  files_written: [list every file path]
  models_defined: [SchemaCtx, SessionCtx, ProjectConfig, ActiveContext, Constraints]
  pyproject_deps: [exact dep strings from pyproject.toml]
  test_status: PASS (run pytest mentally and confirm all pass)
  key_decisions: [any design choices worth carrying forward]
  ---END HANDOFF---
```

---

## Stage 2 — CLI dispatcher and init command

```
[MASTER CONTEXT BLOCK — paste above]
[HANDOFF BLOCK FROM STAGE 1 — paste here]

STAGE: 2 of 8 — CLI dispatcher and init command

GOAL: Build the click CLI entry point and the /ctxpack init flow.

DELIVERABLES:
  1. ctxpack/cli.py — main click group with subcommands:
       ctxpack init       → scaffold .ctx/ in current directory
       ctxpack status     → print current session.yaml summary
       ctxpack audit      → token budget breakdown (stub, full impl Stage 3)
       ctxpack save       → explicit end-of-session save (stub, full impl Stage 4)
       ctxpack restore    → restore a history snapshot (stub, full impl Stage 5)

  2. ctxpack/init.py — full implementation of init logic:
       - Detect if .ctx/ already exists → print status, exit 0
       - Detect language stack (scan for pyproject.toml, package.json,
         go.mod, *.m MATLAB files, Cargo.toml, Makefile)
       - Generate a pre-filled schema.ctx.yaml with detected lang and
         sensible defaults for domain/constraints based on detected stack
       - Create .ctx/ folder structure:
           .ctx/schema.ctx.yaml
           .ctx/session.yaml (empty template)
           .ctx/history/   (empty)
           .ctx/config.yaml
       - Create .ctxignore in repo root (with sensible defaults)
       - Add .ctx/session.yaml and .ctx/history/ to repo's .gitignore
         (but NOT schema.ctx.yaml — that should be committed)
       - Print a rich-formatted success summary showing what was created

  3. ctxpack/config.py — load/save .ctx/config.yaml:
       token_budget:
         reserved: 800
         warn_at: 700
         hard_limit: 900
         model: "claude-sonnet-4-6"
       session:
         auto_confirm: false
         verify_timeout_seconds: 300
         history_keep_days: 30
       watcher:
         idle_minutes: 30

  4. shells/ctxpack.bash + ctxpack.zsh — shell function that maps /ctxpack to ctxpack-cli:
       function /ctxpack() { ctxpack-cli "$@"; }
     (Note: bash/zsh don't allow / in function names — use POSIX-compatible workaround:
      add a shell alias that translates /ctxpack → ctxpack-cli. Document this clearly.)

  5. shells/ctxpack.fish — fish equivalent
  6. shells/ctxpack.ps1 — PowerShell equivalent

  7. tests/test_init.py — tests for init logic:
       - test_init_empty_repo: assert .ctx/ structure created
       - test_init_already_initialized: assert idempotent (no error)
       - test_init_python_repo: assert lang=[python] detected
       - test_init_matlab_repo: assert lang=[matlab] detected
       - test_gitignore_updated: assert session.yaml added to .gitignore

SHELL DISPATCH NOTE:
  Bash and zsh do not allow / in function names. The correct approach:
    Option A: alias — `alias '/ctxpack'='ctxpack-cli'` (works in bash/zsh)
    Option B: name the shell entry point differently and document that
              users type `/ctxpack` only in IDEs/Claude Code where it's
              interpreted as a slash command, and `ctxpack` in raw terminals.
  Implement Option A for shells. Document Option B in README.

RULES:
  - Use click.echo + rich.console for all output
  - All paths resolved with pathlib.Path
  - Never use os.path
  - .ctx/ location is always {cwd}/.ctx/ — no global config path
  - ctxpack-cli must be runnable from any subdirectory of the repo
    (walk up from cwd to find .ctx/)
  - Use rich.tree for the init success summary

OUTPUT FORMAT: Full file content for every deliverable + HANDOFF BLOCK.
```

---

## Stage 3 — Compiler and token budget engine

```
[MASTER CONTEXT BLOCK — paste above]
[HANDOFF BLOCK FROM STAGE 2 — paste here]

STAGE: 3 of 8 — Compiler and token budget engine

GOAL: Build the core compiler that takes schema + session state and emits
      a token-budgeted context block in multiple output formats.

DELIVERABLES:
  1. ctxpack/compiler.py — full implementation:

     class ContextCompiler:
       def __init__(self, schema: SchemaCtx, session: SessionCtx, config: Config)
       def compile(self, budget: int = None) -> CompiledContext
       def emit_yaml(self, ctx: CompiledContext) -> str
       def emit_system_prompt(self, ctx: CompiledContext) -> str
       def emit_mcp_response(self, ctx: CompiledContext) -> dict

     Compilation algorithm (priority order, drop lowest first if over budget):
       1. project.name + project.domain + project.lang   → never drop
       2. constraints.never + constraints.always          → never drop
       3. active_context.task                             → never drop
       4. known_issues                                    → drop oldest if needed
       5. active_context.files + file annotations         → drop if needed
       6. notes                                           → drop if needed
       7. git_summary                                     → drop if needed
       8. conventions                                     → drop if needed
       9. shell_cmds                                      → always drop first

     Token counting:
       - Use tiktoken with cl100k_base encoding (works for all Claude models)
       - Count tokens for each section individually
       - CompiledContext stores: sections_kept, sections_dropped, total_tokens

  2. ctxpack/audit.py — full audit command implementation:
     - Print a rich table with: section, tokens, status (kept/dropped/warn)
     - Detect stale entries:
         * active_files that no longer exist on disk → flag as STALE
         * known_issues that appear in recent git log as "fix:" or "resolve:" → flag as RESOLVED
         * schema.ctx.yaml not modified in >7 days → suggest review
     - Print suggested ctxpack compile command to bring within budget

  3. Update ctxpack/cli.py:
     - Wire `ctxpack audit` to audit.py (was stub in Stage 2)
     - Add `ctxpack compile` subcommand:
         --budget INT (default from config)
         --emit [yaml|system|mcp] (default: yaml)
         --out FILE (optional, print to stdout if not set)

  4. tests/test_compiler.py — comprehensive:
     - test_compile_within_budget: assert total_tokens <= budget
     - test_compile_drops_lowest_priority: assert shell_cmds dropped first
     - test_compile_never_drops_identity: project fields always present
     - test_emit_yaml: valid YAML output
     - test_emit_system_prompt: correct format, starts with "# Project context"
     - test_token_counting: known string → known token count
     - test_audit_stale_file: deleted file → flagged
     - test_audit_resolved_issue: "fix: sqrt(N) normalization" → flagged

  5. tests/test_audit.py — audit-specific tests

SYSTEM PROMPT EMIT FORMAT:
  The emitted system prompt block must look exactly like this:
  ```
  # Project context [ctxpack v{version}]
  project: {name} | {domain} | {lang joined with +}
  task: {active_context.task}
  constraints:
    never: {never list, semicolon-separated}
    always: {always list, semicolon-separated}
  issues: {known_issues, semicolon-separated}
  files: {active_files, comma-separated}
  notes: {notes, semicolon-separated}
  ```
  This format is deliberately terse — every byte counts.
  Include a token count comment at the end: `# {n} tokens`

RULES:
  - tiktoken must be the only token counting library
  - Compiler must be pure functions where possible (no side effects)
  - All emit functions return strings, never print
  - Budget enforcement is hard: if after dropping everything non-essential
    the context still exceeds hard_limit, raise ContextTooLargeError with
    a helpful message telling the user to shorten their schema

OUTPUT FORMAT: Full file content + HANDOFF BLOCK.
```

---

## Stage 4 — Session watcher and extractor

```
[MASTER CONTEXT BLOCK — paste above]
[HANDOFF BLOCK FROM STAGE 3 — paste here]

STAGE: 4 of 8 — Session watcher and end-of-session extractor

GOAL: Build the background watcher that detects session end and the
      extractor that produces session.yaml from repo state.

DELIVERABLES:
  1. ctxpack/watcher.py — session end detection:

     class SessionWatcher:
       """Runs in background. Detects session end via cascade."""
       def start(self, repo_path: Path, on_end: Callable)
       def stop(self)

     Detection cascade (check in order, first hit wins):
       1. SIGHUP received (terminal close)
       2. Watchdog FileSystemEventHandler: no file changes in idle_minutes
       3. Explicit: /ctxpack save called (sets a flag file .ctx/.saving)
       4. Git commit detected (post-commit hook writes .ctx/.commit_hook)

     The watcher writes .ctx/.session_start with ISO timestamp when started.
     On end detected, calls on_end(trigger: str) where trigger is one of:
       "sighup", "idle", "explicit", "commit"

  2. ctxpack/extractor.py — context extraction:

     class ContextExtractor:
       def extract(self, repo_path: Path, schema: SchemaCtx) -> SessionCtx

     Extraction steps:
       a. Read .ctx/.session_start for session start time
       b. Run git diff --name-only HEAD@{session_start} (approximate)
          → changed_files: list[str]
       c. For each changed file, check for @ctx: annotations (first 20 lines)
          → file_annotations: dict[str, str]
       d. Read shell history file ($HISTFILE / ~/.zsh_history / fish history)
          Filter to: commands run after session_start, in repo directory,
          exclude cd/ls/cat/echo. Keep last 8 meaningful commands.
       e. Read any notes added via /ctxpack note during session
          (stored in .ctx/.session_notes)
       f. Detect new errors: scan git diff for lines starting with
          "Error:", "Exception:", "FAIL", "assert" failures
       g. Build SessionCtx with all extracted data

     class GitHelper:
       def get_changed_files(self, since: datetime) -> list[str]
       def get_recent_commit_messages(self, n: int = 5) -> list[str]
       def get_current_branch(self) -> str
       def summarize_diff(self, since: datetime) -> str
         → "{n} files changed, {summary of what changed}"

  3. Update ctxpack/cli.py:
     - Wire `ctxpack save` to extractor + verifier (verifier is Stage 5 stub here)
     - Add `ctxpack note "text"` subcommand:
         Appends a timestamped note to .ctx/.session_notes
         Example: /ctxpack note "RIS normalization fix works, BER hierarchy correct"
     - Add `ctxpack watch` subcommand:
         Starts SessionWatcher in foreground (for debugging)
         Prints trigger reason when session end detected

  4. ctxpack/hooks/post_commit.sh — git hook template:
     #!/bin/sh
     # ctxpack post-commit hook
     # Installed by ctxpack init, touch .ctx/.commit_hook to signal watcher
     touch "$(git rev-parse --show-toplevel)/.ctx/.commit_hook"

  5. Update ctxpack/init.py:
     - Install post_commit.sh to .git/hooks/post-commit
     - If .git/hooks/post-commit already exists, append rather than overwrite
     - Print warning if git hooks cannot be installed (no .git directory)

  6. tests/test_extractor.py:
     - test_extract_changed_files: mock git, assert files extracted
     - test_extract_annotations: file with @ctx: → annotation captured
     - test_extract_notes: .session_notes file → notes in SessionCtx
     - test_extract_no_git: repo with no git → graceful fallback
     - test_git_summarize_diff: mock diff → readable summary string

  7. tests/test_watcher.py:
     - test_watcher_idle_trigger: simulate file idle → on_end called with "idle"
     - test_watcher_commit_trigger: touch .commit_hook → on_end called with "commit"
     - test_watcher_explicit_trigger: touch .saving → on_end called with "explicit"

@CTX: ANNOTATION FORMAT (parse this from source files):
  Any comment line matching: `# @ctx: <text>` or `// @ctx: <text>`
  in the first 30 lines of a file is captured as that file's annotation.
  Multiple @ctx: lines in one file are joined with " | ".
  Example: `# @ctx: entry-point, calls channel_model.m and ris_phase_opt.m`

RULES:
  - Watcher must be a daemon thread (daemon=True), never block the main process
  - Git operations must have timeouts (5s max) — git can hang on network repos
  - Shell history reading must be best-effort: if unreadable, skip silently
  - All file paths in SessionCtx must be relative to repo root (never absolute)
  - extractor.py must work with no git installed (pure file-based fallback)

OUTPUT FORMAT: Full file content + HANDOFF BLOCK.
```

---

## Stage 5 — Verify prompt TUI and history management

```
[MASTER CONTEXT BLOCK — paste above]
[HANDOFF BLOCK FROM STAGE 4 — paste here]

STAGE: 5 of 8 — Verify prompt TUI and history management

GOAL: Build the end-of-session verification UI using rich, and the
      session history system.

DELIVERABLES:
  1. ctxpack/verifier.py — full rich TUI verify prompt:

     class SessionVerifier:
       def verify(self,
                  extracted: SessionCtx,
                  previous: SessionCtx | None,
                  config: Config) -> VerifyResult

     VerifyResult = Enum: CONFIRMED | EDITED | SKIPPED | TIMEOUT

     UI behaviour:
       a. Show a rich Panel with title "ctxpack — session ended"
       b. Show token usage: "{used}/{budget} tok" with color coding:
            green if used < warn_at, yellow if warn_at <= used < hard_limit
       c. Show a diff vs previous session.yaml (if exists):
            + new task / + new files / + new issues (green)
            ~ changed task / ~ changed files (yellow)
            - dropped items (red)
            (unchanged items not shown to reduce noise)
       d. Show dropped sections (if any) with reason "over budget"
       e. Print options: [c] confirm  [e] edit  [s] skip  [?] help
       f. Wait for keypress with timeout (config.verify_timeout_seconds)
          If timeout: auto-confirm, print "Auto-confirmed after {n}s"
       g. If [e]: open extracted YAML in $EDITOR, wait for close,
          re-read and re-validate + re-count tokens before saving
       h. If [?]: print help explaining each option

     Deferred verify:
       If .ctx/.pending_verify exists at session START, show verify
       prompt for the pending session BEFORE injecting context.
       After user confirms, delete .pending_verify.

  2. ctxpack/history.py — session history management:

     class HistoryManager:
       def save(self, session: SessionCtx, repo_path: Path)
         → archives current session.yaml to .ctx/history/YYYY-MM-DD_HHmm.yaml
         → writes new session.yaml
       def list(self, repo_path: Path) -> list[HistoryEntry]
       def restore(self, repo_path: Path, date_str: str) -> SessionCtx
         → fuzzy match: "2025-05-19" matches "2025-05-19_1432.yaml"
       def prune(self, repo_path: Path, keep_days: int)
         → deletes history older than keep_days, skips pinned entries
       def pin(self, repo_path: Path, date_str: str)
         → renames file to YYYY-MM-DD_HHmm.PINNED.yaml

  3. Update ctxpack/cli.py:
     - Wire `ctxpack save` fully (was stub):
         1. Run ContextExtractor.extract()
         2. Run ContextCompiler.compile()
         3. Run SessionVerifier.verify()
         4. If CONFIRMED or EDITED: HistoryManager.save()
         5. If SKIPPED: print "Session context unchanged"
     - Wire `ctxpack restore` fully:
         ctxpack restore           → show list of history, prompt to pick
         ctxpack restore 2025-05-19 → restore that snapshot
         ctxpack restore --pin 2025-05-19 → pin before restoring
     - Add `ctxpack history` subcommand:
         Prints a rich table of all snapshots: date, token count, task preview

  4. tests/test_verifier.py:
     - test_verify_confirm: mock keypress 'c' → CONFIRMED
     - test_verify_skip: mock keypress 's' → SKIPPED
     - test_verify_timeout: no keypress within 1s (short timeout) → CONFIRMED
     - test_verify_diff_shown: previous != extracted → diff lines present in output
     - test_verify_deferred: .pending_verify exists → shown before injection

  5. tests/test_history.py:
     - test_save_archives_previous: old session.yaml → moved to history/
     - test_restore_fuzzy_match: "2025-05-19" → finds closest snapshot
     - test_prune_keeps_pinned: pinned file not deleted
     - test_pin_rename: file renamed with .PINNED suffix

DIFF DISPLAY FORMAT (rich Panel contents):
  Use rich.text.Text with color markup. Never use plain print inside verifier.
  Example output:
  ┌─ ctxpack — session ended · 720/800 tok ──────────────────────────────┐
  │ + task: debugging RIS normalization in ris_mimo_ber.m                │
  │ + issue: sqrt(N) factor missing in phase_norm()                      │
  │ ~ files: [ris_mimo_ber.m, channel_model.m]  (was: [main_sim.m])     │
  │ ✗ dropped: shell_cmds (low priority, budget)                         │
  │                                                                       │
  │ [c] confirm  [e] edit  [s] skip  [?] help  (auto in 300s)           │
  └───────────────────────────────────────────────────────────────────────┘

RULES:
  - verifier.py must work in non-interactive mode (CI) — if not a TTY,
    auto-confirm silently and write a log entry
  - $EDITOR fallback chain: $VISUAL → $EDITOR → "nano" → "notepad" (Windows)
  - History files are never auto-deleted if they're the only snapshot
  - HistoryManager.save() is atomic: write to .yaml.tmp, then rename

OUTPUT FORMAT: Full file content + HANDOFF BLOCK.
```

---

## Stage 6 — Session restore and MCP server

```
[MASTER CONTEXT BLOCK — paste above]
[HANDOFF BLOCK FROM STAGE 5 — paste here]

STAGE: 6 of 8 — Session restore (/ctxpack at session start) and MCP server

GOAL: Build the session START flow (inject context when user types /ctxpack
      in an existing repo) and the optional MCP server mode.

DELIVERABLES:
  1. ctxpack/session.py — session start logic:

     class SessionManager:
       def start(self, repo_path: Path) -> StartResult

     StartResult fields:
       mode: Literal["init", "restore", "empty"]
       context_block: str  ← compiled system prompt text
       token_count: int
       drift_warnings: list[DriftWarning]

     Start flow:
       1. Find repo root (walk up from cwd to find .ctx/)
          If not found → print friendly message, suggest ctxpack init
       2. Check for .ctx/.pending_verify → run deferred verify first
       3. Load session.yaml + schema.ctx.yaml
       4. Run drift detection:
            a. active_files that don't exist → DriftWarning(type="missing_file")
            b. known_issues resolved in git log → DriftWarning(type="resolved_issue")
            c. schema.ctx.yaml not updated in >7 days → DriftWarning(type="stale_schema")
       5. Compile context with ContextCompiler
       6. Detect inject mode:
            CLAUDE_CODE env var set → write to .ctx/.injected_context
              (Claude Code reads this via MCP or --context-file flag)
            MCP server running → send via tool call
            Otherwise → print formatted context block for copy-paste
       7. Write .ctx/.session_start with current ISO timestamp
       8. Start SessionWatcher as daemon thread
       9. Register atexit handler to trigger save on clean Python exit

     DriftWarning display (rich warning panel, shown before context):
       ⚠ 2 drift warnings detected:
         • active_file "ris_mimo_ber.m" not found on disk
         • issue "sqrt(N) bug" may be resolved (seen in commit: fix: phase_norm)
       Run /ctxpack audit to review and clean up.

  2. ctxpack/mcp_server.py — MCP server (httpx + asyncio):

     Serves on localhost:6754 (configurable).
     Implements MCP tool protocol with these tools:

     ctxpack_get_context:
       input: {}
       output: { context: str, token_count: int, drift_warnings: list }
       → returns compiled context block for current session

     ctxpack_save_note:
       input: { note: str }
       output: { saved: bool }
       → appends note to .ctx/.session_notes

     ctxpack_audit:
       input: {}
       output: { sections: list, total_tokens: int, warnings: list }
       → returns audit data as structured JSON

     ctxpack_save_session:
       input: { auto_confirm: bool = false }
       output: { result: str }
       → triggers end-of-session save

     MCP config snippet (printed on ctxpack serve start):
       mcp_servers:
         - name: ctxpack
           url: http://localhost:6754/mcp
           tools: [ctxpack_get_context, ctxpack_save_note,
                   ctxpack_audit, ctxpack_save_session]

  3. Update ctxpack/cli.py:
     - Wire the main `ctxpack` command (no subcommand) to SessionManager.start()
       This is what /ctxpack calls with no arguments.
     - Add `ctxpack serve` subcommand:
         Starts MCP server in foreground
         Prints the mcp_servers YAML config block on startup
     - Update `ctxpack status` to show:
         • Current session.yaml summary (task, files, issues, token count)
         • Watcher status: running / not running
         • MCP server status: running on :6754 / not running
         • Last saved: relative time (e.g. "2h ago")
         • Drift warnings if any

  4. tests/test_session.py:
     - test_start_no_ctx: no .ctx/ → friendly message, exit 0
     - test_start_restore: valid session.yaml → context injected
     - test_start_drift_missing_file: deleted file → DriftWarning shown
     - test_start_drift_resolved_issue: fix commit → DriftWarning shown
     - test_start_pending_verify: .pending_verify exists → deferred verify runs

  5. tests/test_mcp.py:
     - test_mcp_get_context: GET /mcp → valid context returned
     - test_mcp_save_note: POST note → appears in .session_notes
     - test_mcp_audit: GET audit → structured JSON with sections

CLAUDE CODE INTEGRATION NOTE:
  When CLAUDE_CODE=1 env var is set (Claude Code sets this automatically),
  ctxpack writes the compiled context to .ctx/.injected_context as plain text.
  Claude Code can be configured to read this file via:
    --context-file .ctx/.injected_context
  Document this in README under "Claude Code integration".

RULES:
  - MCP server is optional — if httpx not installed, ctxpack serve prints
    "Install httpx for MCP server: pip install ctxpack[mcp]"
  - SessionManager.start() must complete in <2 seconds on a normal repo
  - Drift detection must not make network calls — local git log only
  - atexit handler must be idempotent (safe to register multiple times)

OUTPUT FORMAT: Full file content + HANDOFF BLOCK.
```

---

## Stage 7 — Shell installers, README, and packaging

```
[MASTER CONTEXT BLOCK — paste above]
[HANDOFF BLOCK FROM STAGE 6 — paste here]

STAGE: 7 of 8 — Shell installers, README, and packaging

GOAL: Make ctxpack installable, documented, and distributable.

DELIVERABLES:
  1. ctxpack/installer.py — handles post-install shell setup:

     class ShellInstaller:
       def detect_shell(self) -> Literal["bash", "zsh", "fish", "powershell", "unknown"]
       def install(self, shell: str = None) -> InstallResult
         → copies the right shell script to appropriate location
         → appends source line to ~/.bashrc / ~/.zshrc / ~/.config/fish/config.fish
         → prints instructions for PowerShell profile
       def uninstall(self, shell: str = None) -> bool

     Add `ctxpack install-shell` CLI subcommand:
       Detects shell, installs dispatch function, prints what was done.
       --shell SHELL to override detection.
       --dry-run to preview without changing anything.

  2. shells/ctxpack.bash — complete bash/zsh dispatch:
     The /ctxpack alias approach:
       # Add to ~/.bashrc or ~/.zshrc
       # ctxpack — session context manager
       # Usage: /ctxpack [subcommand] [options]
       alias '/ctxpack'='ctxpack-cli'
       # Also register without slash for terminals that strip it:
       alias 'ctxpack'='ctxpack-cli'

  3. shells/ctxpack.fish — fish dispatch:
       function /ctxpack
         ctxpack-cli $argv
       end
       # fish allows / in function names

  4. shells/ctxpack.ps1 — PowerShell:
       function Invoke-Ctxpack { ctxpack-cli @args }
       Set-Alias -Name '/ctxpack' -Value Invoke-Ctxpack
       Set-Alias -Name 'ctxpack' -Value Invoke-Ctxpack

  5. README.md — complete, production-quality:

     Sections (in order):
       # ctxpack
       One-line description.
       Badges: PyPI version, Python 3.11+, License MIT, CI status

       ## What it does
       3-paragraph explanation of the problem and solution.
       The core loop (numbered list, 5 steps).

       ## Install
       pip install ctxpack
       ctxpack install-shell
       # restart terminal, then:
       /ctxpack init

       ## Quick start
       Step-by-step for a new repo (5 commands).
       Step-by-step for an existing repo (3 commands).

       ## The session loop
       Diagram (ASCII) showing start → build → end → verify → save → restore.

       ## schema.ctx.yaml reference
       Full annotated example with every field documented.

       ## Commands
       Table: command | description | example

       ## IDE integrations
       VSCode, JetBrains (coming soon), Claude Code (now).
       Claude Code integration instructions (--context-file).

       ## Token budget
       Explain reservation concept, default 800, how to configure.
       Show audit output example.

       ## Configuration reference
       Full .ctx/config.yaml with every field documented.

       ## Contributing
       Link to CONTRIBUTING.md.

       ## License
       MIT.

  6. CONTRIBUTING.md:
     - Dev setup (python -m venv, pip install -e ".[dev]")
     - Running tests (pytest tests/ -v --cov=ctxpack)
     - Adding a new emit format (step-by-step)
     - Adding a new detector (step-by-step)
     - PR checklist (tests pass, types correct, docs updated)

  7. pyproject.toml updates:
     - Add [project.optional-dependencies]:
         dev = [pytest, pytest-cov, pytest-mock, ruff, mypy]
         mcp = [httpx, anyio]
     - Add [tool.ruff] config
     - Add [tool.mypy] config (strict = true)
     - Add [tool.pytest.ini_options] (testpaths = ["tests"])
     - Ensure entry_points installs both ctxpack-cli and ctxpack

  8. .ctx/schema.ctx.yaml (dogfooding — ctxpack's own context):
     project:
       name: ctxpack
       domain: developer-tooling
       lang: [python]
       entry_point: ctxpack/cli.py
     constraints:
       never: ["hardcode paths", "use os.path instead of pathlib"]
       always: ["type hints on all functions", "docstrings on all classes"]
     active_context:
       task: building ctxpack from scratch to PR-ready

RULES:
  - README must be written for a developer who has never heard of ctxpack
  - Every code example in README must actually work with the built package
  - pyproject.toml must produce a clean `pip install .` with no warnings
  - CONTRIBUTING.md dev setup must work on macOS, Linux, and Windows

OUTPUT FORMAT: Full file content for every deliverable + HANDOFF BLOCK.
```

---

## Stage 8 — Full test suite, CI, and PR prep

```
[MASTER CONTEXT BLOCK — paste above]
[HANDOFF BLOCK FROM STAGE 7 — paste here]

STAGE: 8 of 8 — Full test suite, CI workflow, and PR preparation

GOAL: Write comprehensive tests for all untested paths, add GitHub Actions CI,
      and produce a PR-ready repo with clean git history.

DELIVERABLES:
  1. tests/test_integration.py — end-to-end integration tests using tmp_path:

     test_full_init_to_save:
       1. Create empty tmp dir
       2. Run ctxpack init
       3. Assert .ctx/ structure correct
       4. Create a Python file with @ctx: annotation
       5. Run extractor manually
       6. Assert annotation captured in SessionCtx
       7. Run compiler
       8. Assert output within budget
       9. Run verifier in auto-confirm mode
       10. Assert session.yaml written
       11. Assert history/ has one snapshot

     test_full_restore_cycle:
       1. Init repo, create session.yaml with known content
       2. Run SessionManager.start()
       3. Assert compiled context contains expected fields
       4. Assert .session_start written

     test_drift_detection_end_to_end:
       1. Init repo, create session.yaml with active_file="deleted.py"
       2. Do NOT create deleted.py
       3. Run SessionManager.start()
       4. Assert DriftWarning(type="missing_file") in StartResult

     test_token_budget_enforced:
       1. Create schema with constraints list that is 1000 tokens alone
       2. Run compiler with budget=800
       3. Assert ContextTooLargeError raised with helpful message

     test_note_command:
       1. Init repo
       2. Run ctxpack note "test note"
       3. Run extractor
       4. Assert "test note" in SessionCtx.notes

  2. tests/test_compiler_edge_cases.py:
     - test_empty_schema: minimal schema (name+domain+lang only) → compiles
     - test_unicode_in_constraints: emoji/CJK chars counted correctly
     - test_very_long_task: task > 200 chars → truncated with "..." at emit
     - test_all_sections_fit: schema designed to fit exactly 799 tokens → compiles
     - test_hard_limit_exceeded: schema over hard_limit → ContextTooLargeError

  3. .github/workflows/ci.yml — GitHub Actions:
     name: CI
     on: [push, pull_request]
     jobs:
       test:
         strategy:
           matrix:
             os: [ubuntu-latest, macos-latest, windows-latest]
             python-version: ["3.11", "3.12"]
         steps:
           - uses: actions/checkout@v4
           - uses: actions/setup-python@v5
             with: python-version: ${{ matrix.python-version }}
           - run: pip install -e ".[dev]"
           - run: pytest tests/ -v --cov=ctxpack --cov-report=xml
           - run: ruff check ctxpack/
           - run: mypy ctxpack/ --strict
           - uses: codecov/codecov-action@v4

  4. .github/PULL_REQUEST_TEMPLATE.md:
     ## Summary
     <!-- What does this PR do? -->

     ## Changes
     - [ ] New feature / Bug fix / Refactor / Docs

     ## Testing
     - [ ] Tests added for all new code
     - [ ] `pytest tests/ -v` passes locally
     - [ ] `ruff check ctxpack/` passes
     - [ ] `mypy ctxpack/ --strict` passes

     ## ctxpack checklist
     - [ ] Token budget enforcement tested
     - [ ] Works on macOS + Linux (Windows if relevant)
     - [ ] .ctx/schema.ctx.yaml updated if behaviour changed
     - [ ] README updated if user-facing change

  5. .github/ISSUE_TEMPLATE/bug_report.md — standard bug report template

  6. Final audit — run through this checklist and fix anything that fails:
     [ ] pip install . completes cleanly
     [ ] ctxpack init works in an empty directory
     [ ] ctxpack init detects Python/Node/MATLAB correctly
     [ ] /ctxpack (via alias) works in bash
     [ ] ctxpack save with auto_confirm=true writes session.yaml
     [ ] ctxpack audit prints correct token counts
     [ ] ctxpack restore retrieves a snapshot correctly
     [ ] ctxpack serve starts MCP server (if httpx installed)
     [ ] All 3 emit formats produce valid output
     [ ] pytest tests/ passes with >85% coverage
     [ ] ruff check produces zero warnings
     [ ] mypy --strict produces zero errors
     [ ] README quick start section works end-to-end

  7. Produce a RELEASE_NOTES.md for v0.1.0:
     ## ctxpack v0.1.0
     Initial release.
     ### Features
     - /ctxpack init — scaffold session context in any repo
     - /ctxpack — restore context at session start
     - /ctxpack save — end-of-session extraction with verify prompt
     - /ctxpack audit — token budget breakdown and stale detection
     - /ctxpack note — add notes during a session
     - /ctxpack restore — restore historical snapshots
     - /ctxpack serve — MCP server for Claude Code integration
     - Shell dispatch: bash, zsh, fish, PowerShell
     - Token budget engine with tiktoken
     - Context drift detection
     ### Known limitations
     - IDE extensions (VSCode, JetBrains) coming in v0.2.0
     - GitHub Action coming in v0.2.0

RULES:
  - Integration tests must use pytest's tmp_path fixture — never touch real $HOME
  - CI matrix must include Windows despite it being harder — ctxpack claims
    to work there
  - Coverage must be >85% on ctxpack/ (not counting mcp_server.py which
    needs a running server)
  - mypy strict means: no Any, no implicit Optional, no untyped defs
  - ruff rules to enable: E, F, I, N, UP, B, SIM

FINAL OUTPUT FORMAT:
  All files with full content.
  Then a FINAL STATUS BLOCK:

  ---FINAL STATUS---
  total_files_written: N
  test_coverage_estimated: XX%
  passing_checks: [pytest, ruff, mypy, pip_install]
  known_gaps: [anything left for v0.2.0]
  pr_ready: YES / NO (and why if NO)
  first_commit_message: "feat: initial ctxpack v0.1.0 — session context manager"
  ---END FINAL STATUS---
```

---

## Appendix A — Quick reference card

```
COMMAND SUMMARY (paste into any stage if model forgets)

/ctxpack              → session start (restore context)
/ctxpack init         → scaffold empty repo
/ctxpack save         → end-of-session save with verify
/ctxpack note "text"  → add note to current session
/ctxpack audit        → token budget breakdown
/ctxpack status       → current session summary
/ctxpack restore      → restore historical snapshot
/ctxpack history      → list all snapshots
/ctxpack serve        → start MCP server
/ctxpack install-shell → install shell dispatch function
/ctxpack compile      → emit context block to stdout
```

## Appendix B — Token budget quick reference

```
DEFAULT BUDGET ALLOCATION (800 tokens total):
  identity (name+domain+lang):  ~120 tok  → never drop
  constraints (never+always):   ~180 tok  → never drop
  active task:                  ~200 tok  → never drop
  known issues:                 ~160 tok  → drop oldest first
  active files + @ctx:          ~100 tok  → drop if needed
  overhead (YAML keys, format):  ~40 tok  → fixed cost
  ─────────────────────────────────────────
  total:                         800 tok  → hard limit: 900
```

## Appendix C — File dot-conventions

```
.ctx/
  schema.ctx.yaml      → committed to git, human-authored
  session.yaml         → gitignored, auto-managed
  config.yaml          → committed to git (no secrets)
  history/             → gitignored, auto-managed
  .session_start       → temp, deleted on save
  .session_notes       → temp, consumed by extractor on save
  .pending_verify      → temp, deleted after verify shown
  .commit_hook         → temp, signal from git post-commit hook
  .saving              → temp, signal for explicit save trigger
  .injected_context    → temp, for Claude Code --context-file
```
