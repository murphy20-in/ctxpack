# ctxpack — Retrieval Pipeline

## Overview

The retrieval pipeline governs how ctxpack locates, loads, and injects previously saved context into a new LLM session. It is the inverse of the save pipeline: instead of extracting state from the repository and persisting it, retrieval reads persisted state and injects it into the LLM.

---

## Retrieval Flow

```
User types /ctxpack in repo
        │
        ▼
┌─────────────────────────────┐
│  1. REPO ROOT DETECTION     │  Walk up from cwd to find .ctx/
└─────────────┬───────────────┘
              │ found?
        ┌─────┴─────┐
        │           │
        ▼           ▼
   ┌────────┐  ┌──────────┐
   │  2a.   │  │   2b.    │  Not found → print "init first"
   │ Load   │  │ Suggest  │  Exit 0
   │ State  │  │ Init     │
   └───┬────┘  └──────────┘
       │
       ▼
┌─────────────────────────────┐
│  3. DEFERRED VERIFY CHECK   │  .ctx/.pending_verify exists?
└─────────────┬───────────────┘
              │ yes? run verify on pending session first
              │
              ▼
┌─────────────────────────────┐
│  4. DRIFT DETECTION         │  Compare persisted state to repo reality
└─────────────┬───────────────┘
              │
              ▼
┌─────────────────────────────┐
│  5. CONTEXT COMPILATION     │  Compile token-budgeted context block
└─────────────┬───────────────┘
              │
              ▼
┌─────────────────────────────┐
│  6. INJECTION MODE DETECT   │  Claude Code / MCP / stdout
└─────────────┬───────────────┘
              │
              ▼
┌─────────────────────────────┐
│  7. SESSION START           │  Write .session_start, boot watcher
└─────────────┬───────────────┘
              │
              ▼
         Context injected — session begins
```

---

## Step Details

### Step 1: Repo Root Detection

The repo root is always the nearest ancestor of `cwd` containing a `.ctx/` directory:

```python
from pathlib import Path

def find_repo_root(cwd: Path) -> Path | None:
    """Walk up from cwd to find .ctx/ directory."""
    for parent in [cwd] + list(cwd.parents):
        if (parent / ".ctx").is_dir():
            return parent
    return None
```

**Rules:**
- No environment variables for repo location
- No global config paths
- Must work from any subdirectory
- Must complete in < 100ms on typical repos (< 10 levels deep)

### Step 2a: Load State

From the repo root, load three files:

```python
def load_state(repo_path: Path) -> tuple[SchemaCtx, SessionCtx, Config]:
    schema = SchemaCtx.from_yaml(repo_path / ".ctx" / "schema.ctx.yaml")
    session = SessionCtx.from_yaml(repo_path / ".ctx" / "session.yaml")
    config = Config.from_yaml(repo_path / ".ctx" / "config.yaml")
    return schema, session, config
```

**Error handling:**
- Missing schema.ctx.yaml → exit with message "schema.ctx.yaml missing, run /ctxpack init"
- Missing session.yaml → continue with empty session (first-time start)
- Missing config.yaml → use built-in defaults
- Invalid YAML → Pydantic ValidationError with field-level error messages

### Step 3: Deferred Verify Check

If `.ctx/.pending_verify` exists from a previous incomplete save:

```python
def check_pending_verify(repo_path: Path) -> PendingVerify | None:
    pending_path = repo_path / ".ctx" / ".pending_verify"
    if pending_path.exists():
        data = yaml.safe_load(pending_path.read_text())
        pending_path.unlink()
        return PendingVerify(**data)
    return None
```

The pending verify contains:
```yaml
session_data: <serialized SessionCtx>
previous_hash: <sha256 of previous session.yaml>
created_at: <ISO timestamp>
```

If pending verify exists, the SessionVerifier displays its prompt before context injection. This ensures no session save is ever silently dropped.

### Step 4: Drift Detection

Three drift types are checked before compilation:

| Drift Type | Detection Logic |
|------------|----------------|
| **Missing file** | For each entry in `session.context.active_files`, check `(repo_path / file).exists()` |
| **Resolved issue** | For each issue in `session.context.known_issues`, run `git log --oneline --grep="fix:" --grep="resolve:"` and check for substring matches |
| **Stale schema** | Check `mtime` of `schema.ctx.yaml` — if > 7 days old, flag it |

**Rules:**
- Drift detection is local only — no network calls
- Git operations have a 5-second timeout
- Drift warnings are informational — they never block session start
- Warnings are displayed in a rich warning panel before the context block

### Step 5: Context Compilation

Delegated to `ContextCompiler.compile()`:
- Receives schema + session + config as in-memory objects
- Produces `CompiledContext` with sections_kept, sections_dropped, total_tokens
- Budget from config (default 800 tokens)
- See [prompt_assembly.md](./prompt_assembly.md) for full compilation algorithm

### Step 6: Injection Mode Detection

```python
def detect_injection_mode() -> Literal["claude_code", "mcp", "stdout"]:
    if os.environ.get("CLAUDE_CODE"):
        return "claude_code"
    if mcp_server_running():
        return "mcp"
    return "stdout"
```

#### Claude Code Mode
- Write compiled context to `.ctx/.injected_context`
- Claude Code reads via `--context-file .ctx/.injected_context`
- No additional formatting needed — plain text context block

#### MCP Mode
- Return context via `ctxpack_get_context` tool response
- Structured JSON with context, token_count, drift_warnings
- Consumed by IDE plugin or Claude Code MCP integration

#### Stdout Mode
- Print formatted context block with clear start/end markers
- User copy-pastes into LLM chat
- Includes instructions: "Copy this block into your LLM's system prompt"

### Step 7: Session Start

```python
def start_session(repo_path: Path) -> None:
    # 1. Write .session_start timestamp
    (repo_path / ".ctx" / ".session_start").write_text(
        datetime.now().isoformat()
    )
    # 2. Start watcher daemon
    watcher = SessionWatcher()
    watcher.start(repo_path, on_end_callback)
    # 3. Register atexit handler
    atexit.register(lambda: save_on_exit(repo_path))
```

---

## Retrieval Performance Budget

| Step | Budget | Notes |
|------|--------|-------|
| Repo root detection | < 100ms | Walk up from cwd, not recursive scan |
| Load state | < 50ms | Three small YAML files |
| Deferred verify | < 100ms | One small file read + conditional |
| Drift detection | < 2s | Git operations timed out at 5s each |
| Context compilation | < 500ms | Pure computation, no I/O |
| Injection | < 50ms | File write or print |
| **Total** | **< 2.8s** | Worst case: drift detection hits git |

---

## Error Recovery

| Failure Mode | Recovery |
|-------------|----------|
| Repo root not found | Print friendly message, suggest `init` |
| Corrupted session.yaml | Warn, continue with empty session |
| Corrupted schema.ctx.yaml | ValidationError with field details, exit |
| Git unavailable | Skip git-dependent drift checks |
| Shell history unreadable | Skip shell commands extraction |
| Watcher fails to start | Print warning, continue without watcher |
| atexit handler duplicate | Idempotent — safe to call multiple times |
