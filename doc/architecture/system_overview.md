# ctxpack — System Overview

## What is ctxpack?

ctxpack is a **universal session-context manager for LLM-assisted development**. It solves the fundamental problem of context loss between LLM coding sessions: every time a developer starts a new chat with an AI assistant, all project knowledge — conventions, current task, known issues, active files — must be re-explained from scratch.

ctxpack captures, compresses, and restores this context automatically. One command (`/ctxpack`) handles everything.

---

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                              │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌───────────────────┐  │
│  │ /ctxpack │  │ /ctxpack │  │ /ctxpack │  │ /ctxpack serve    │  │
│  │  (init)  │  │ (restore)│  │  (save)  │  │ (MCP server)      │  │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────────┬──────────┘  │
│       │              │              │                  │            │
├───────┼──────────────┼──────────────┼──────────────────┼────────────┤
│       ▼              ▼              ▼                  ▼            │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                    CLI DISPATCHER (cli.py)                   │   │
│  │  click group: init | save | restore | audit | compile |     │   │
│  │               status | history | note | watch | serve       │   │
│  └──────────┬──────────────────────────────────────────────────┘   │
│             │                                                       │
├─────────────┼───────────────────────────────────────────────────────┤
│  CORE       │                                                       │
│  ENGINES    ▼                                                       │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────────┐    │
│  │  Init Engine   │  │ Session Manager│  │ Context Extractor  │    │
│  │  (init.py)     │  │ (session.py)   │  │ (extractor.py)     │    │
│  │                │  │                │  │                    │    │
│  │ • scaffold     │  │ • start flow   │  │ • git diff scan    │    │
│  │ • detect lang  │  │ • drift detect │  │ • @ctx: parse      │    │
│  │ • gitignore    │  │ • inject mode  │  │ • shell history    │    │
│  │ • git hooks    │  │ • watcher boot │  │ • note collection  │    │
│  └────────────────┘  └────────────────┘  └────────────────────┘    │
│                                                                     │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────────┐    │
│  │   Compiler     │  │   Verifier     │  │  History Manager   │    │
│  │ (compiler.py)  │  │ (verifier.py)  │  │  (history.py)      │    │
│  │                │  │                │  │                    │    │
│  │ • compile()    │  │ • rich TUI     │  │ • save/archive     │    │
│  │ • emit_yaml()  │  │ • diff display │  │ • restore/fuzzy    │    │
│  │ • emit_system()│  │ • timeout      │  │ • prune/pin        │    │
│  │ • emit_mcp()   │  │ • editor open  │  │ • atomic writes    │    │
│  │ • PURE/NO I/O  │  │ • auto-confirm │  │                    │    │
│  └────────────────┘  └────────────────┘  └────────────────────┘    │
│                                                                     │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────────┐    │
│  │ Session Watcher│  │  MCP Server    │  │  Audit Engine      │    │
│  │ (watcher.py)   │  │ (mcp_server.py)│  │  (audit.py)        │    │
│  │                │  │                │  │                    │    │
│  │ • SIGHUP       │  │ • get_context  │  │ • token breakdown  │    │
│  │ • file idle    │  │ • save_note    │  │ • stale detection  │    │
│  │ • commit hook  │  │ • audit        │  │ • resolved issues  │    │
│  │ • daemon thread│  │ • save_session │  │ • schema freshness │    │
│  └────────────────┘  └────────────────┘  └────────────────────┘    │
│                                                                     │
├─────────────────────────────────────────────────────────────────────┤
│  DATA LAYER                                                         │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────────┐    │
│  │  Models        │  │  Config        │  │  Shell Dispatch    │    │
│  │ (models/)      │  │ (config.py)    │  │  (shells/)         │    │
│  │                │  │                │  │                    │    │
│  │ • SchemaCtx    │  │ • token budget │  │ • ctxpack.bash     │    │
│  │ • SessionCtx   │  │ • session opts │  │ • ctxpack.zsh      │    │
│  │ • Pydantic v2  │  │ • watcher opts │  │ • ctxpack.fish     │    │
│  │                │  │                │  │ • ctxpack.ps1      │    │
│  └────────────────┘  └────────────────┘  └────────────────────┘    │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Subsystem Breakdown

### 1. CLI Dispatcher (`cli.py`)
The entry point for all user interactions. Built with click, it provides a command group with subcommands. The bare `ctxpack` command (no subcommand) triggers session restore. Registered as `ctxpack-cli` via pyproject.toml `[project.scripts]`.

**Commands:**
| Command | Purpose | Implementation Stage |
|---------|---------|---------------------|
| `ctxpack` (bare) | Session restore / start | Phase 8 (session) |
| `ctxpack init` | Scaffold .ctx/ in repo | Phase 4 |
| `ctxpack save` | Explicit end-of-session save | Phase 8 (verifier) |
| `ctxpack status` | Show current session summary | Phase 8 (session) |
| `ctxpack audit` | Token budget breakdown | Phase 4 |
| `ctxpack compile` | Emit context block | Phase 4 |
| `ctxpack note "text"` | Add session note | Phase 8 (extractor) |
| `ctxpack restore` | Restore history snapshot | Phase 8 (history) |
| `ctxpack history` | List all snapshots | Phase 8 (history) |
| `ctxpack watch` | Start watcher foreground | Phase 8 (watcher) |
| `ctxpack serve` | Start MCP server | Phase 8 (MCP) |
| `ctxpack install-shell` | Install shell dispatch | Phase 10 |

### 2. Init Engine (`init.py`)
Scaffolds the `.ctx/` directory structure in a new repository. Detects the project's language stack by scanning for build files (pyproject.toml, package.json, go.mod, Cargo.toml, etc.). Generates a pre-filled `schema.ctx.yaml` with sensible defaults. Updates `.gitignore` to exclude session state while committing the schema.

### 3. Session Manager (`session.py`)
Orchestrates the session start flow: find repo root → check pending verify → load schema + session → run drift detection → compile context → detect injection mode → write `.session_start` → boot watcher daemon → register atexit handler. Completes in under 2 seconds.

### 4. Context Extractor (`extractor.py`)
End-of-session intelligence gatherer. Scans git diffs for changed files, parses `@ctx:` annotations in source files, reads shell history for relevant commands, collects session notes, and detects new errors. Builds a `SessionCtx` from all extracted signals.

### 5. Compiler (`compiler.py`)
**The pure core of ctxpack.** Takes a `SchemaCtx` + `SessionCtx` + `Config` and produces a token-budgeted `CompiledContext`. Uses tiktoken for counting. Applies a 9-level priority eviction algorithm to stay within budget. Emits in three formats: YAML, terse system prompt, or MCP JSON response. **No side effects, no I/O.**

### 6. Verifier TUI (`verifier.py`)
Rich-based terminal UI shown at session end. Displays a diff against the previous session, token usage with color coding, and dropped sections. Offers `[c]onfirm`, `[e]dit`, `[s]kip`, `[?]help` options. Auto-confirms on timeout or when no TTY is detected.

### 7. Session Watcher (`watcher.py`)
Background daemon thread that detects session end via a cascade: SIGHUP signal → watchdog file-idle timeout → explicit `/ctxpack save` → git post-commit hook. Uses temp file signaling (`.ctx/.saving`, `.ctx/.commit_hook`). Never blocks the main process.

### 8. MCP Server (`mcp_server.py`)
Optional HTTP server on `localhost:6754` implementing the MCP tool protocol. Exposes tools: `ctxpack_get_context`, `ctxpack_save_note`, `ctxpack_audit`, `ctxpack_save_session`. Requires httpx (installed via `pip install ctxpack[mcp]`).

### 9. History Manager (`history.py`)
Archives session snapshots to `.ctx/history/YYYY-MM-DD_HHmm.yaml`. Supports fuzzy restore by date, pinning (immune to pruning), and automatic pruning of old snapshots. All writes are atomic (tmp + rename).

---

## Data Flow

```
                    ┌──────────┐
                    │   INIT   │  /ctxpack init
                    └────┬─────┘
                         │ scaffold .ctx/
                         ▼
              ┌──────────────────┐
              │  SESSION START   │  /ctxpack (bare)
              │                  │
              │ load schema.yaml │
              │ load session.yaml│
              │ drift detection  │
              │ compile context  │
              │ inject → LLM     │
              └────────┬─────────┘
                       │
                       ▼
              ┌──────────────────┐
              │   WORK SESSION   │  developer + LLM coding
              │                  │
              │ watcher running  │  ← daemon thread
              │ /ctxpack note    │  ← optional mid-session
              └────────┬─────────┘
                       │ trigger: idle / SIGHUP / commit / explicit
                       ▼
              ┌──────────────────┐
              │    EXTRACT       │  ContextExtractor
              │                  │
              │ git diff scan    │
              │ @ctx: parse      │
              │ shell history    │
              │ notes collection │
              └────────┬─────────┘
                       │
                       ▼
              ┌──────────────────┐
              │    COMPILE       │  ContextCompiler (PURE)
              │                  │
              │ priority eviction│
              │ token budgeting  │
              │ format emission  │
              └────────┬─────────┘
                       │
                       ▼
              ┌──────────────────┐
              │    VERIFY        │  SessionVerifier (rich TUI)
              │                  │
              │ diff display     │
              │ user confirm/    │
              │ edit / skip      │
              └────────┬─────────┘
                       │ confirmed
                       ▼
              ┌──────────────────┐
              │     SAVE         │  HistoryManager
              │                  │
              │ archive old      │
              │ write new        │
              │ atomic rename    │
              └────────┬─────────┘
                       │
                       ▼
              ┌──────────────────┐
              │ NEXT SESSION     │  /ctxpack → restore
              └──────────────────┘
```

---

## Module Dependency Graph

```
cli.py
├── init.py
│   └── models/schema.py
├── session.py
│   ├── compiler.py        ← PURE, no deps on I/O modules
│   │   ├── models/schema.py
│   │   ├── models/session.py
│   │   └── config.py
│   ├── extractor.py
│   │   ├── models/schema.py
│   │   └── models/session.py
│   ├── verifier.py
│   │   ├── models/session.py
│   │   └── config.py
│   ├── watcher.py         ← ISOLATED, no compiler/verifier deps
│   └── history.py
│       └── models/session.py
├── audit.py
│   ├── compiler.py
│   └── config.py
├── config.py
│   └── (pyyaml)
└── mcp_server.py          ← ISOLATED behind interface
    ├── compiler.py
    └── config.py
```

**Key isolation rules:**
- `compiler.py` has **zero** I/O dependencies — pure functions only
- `watcher.py` is isolated from compiler and verifier logic
- `verifier.py` never mutates compiler state
- `mcp_server.py` is isolated behind an interface layer

---

## Configuration Hierarchy

ctxpack uses three configuration files with distinct ownership:

| File | Owner | Committed | Purpose |
|------|-------|-----------|---------|
| `.ctx/schema.ctx.yaml` | Human | ✅ Yes | Project identity, conventions, constraints |
| `.ctx/session.yaml` | Machine | ❌ Gitignored | Current session state, auto-managed |
| `.ctx/config.yaml` | Human | ✅ Yes | Tool configuration (budgets, timeouts) |

### Configuration Loading Order
1. **Built-in defaults** (hardcoded in `config.py`)
2. **`.ctx/config.yaml`** (overrides defaults)
3. **CLI flags** (override config.yaml per invocation)

---

## Extension Points

1. **Emit formats**: Add new `emit_*` methods to `ContextCompiler` for new output formats
2. **Detectors**: Add new language/framework detection logic to `init.py`
3. **Injection modes**: Add new context injection targets beyond Claude Code / MCP / copy-paste
4. **Watcher triggers**: Add new session-end detection mechanisms to the watcher cascade
5. **MCP tools**: Add new tool endpoints to the MCP server

---

## Error Propagation Model

ctxpack uses a layered error handling strategy:

| Layer | Strategy | Example |
|-------|----------|---------|
| **Models** | Pydantic `ValidationError` | Invalid schema.ctx.yaml fields |
| **Compiler** | `ContextTooLargeError` | Identity fields alone exceed hard_limit |
| **Git operations** | 5-second timeout → graceful skip | `git diff` hangs on network repo |
| **Shell history** | Best-effort → silent skip | `$HISTFILE` unreadable |
| **Watcher** | Daemon thread → never crashes main | Watchdog filesystem error |
| **Verifier** | Non-TTY → auto-confirm | Running in CI pipeline |
| **MCP server** | Optional import → helpful error | httpx not installed |
| **File I/O** | Atomic writes → no partial state | Power loss during save |

**Critical invariant**: No error in a non-essential subsystem (watcher, shell history, git) should ever prevent the core flow (compile → verify → save) from completing.
