# ctxpack — Failure Mode Matrix

## Overview
This matrix enumerates every known failure scenario in ctxpack, organized by subsystem. Each entry includes detection method, severity, and recovery behavior.

---

## Core Compiler Failures

| ID | Failure Scenario | Detection | Severity | Recovery |
|----|-----------------|-----------|----------|----------|
| F001 | Schema constraints list alone exceeds hard_limit (900 tokens) | ContextTooLargeError raised during compile | HIGH | Print message: "Your constraints alone exceed the budget. Shorten constraints or increase budget in config.yaml" |
| F002 | Token budget set to 0 or negative in config | Config validation at load | MEDIUM | Clamp to DEFAULT_TOKEN_BUDGET (800); log warning |
| F003 | Empty schema (no project name) | Pydantic ValidationError at SchemaCtx construction | CRITICAL | Print field-level error; exit with instructions to fix schema.ctx.yaml |
| F004 | Unknown emit format requested | ValueError in emit dispatch | LOW | Fall back to emit_yaml; log warning |

## Init & Scaffold Failures

| ID | Failure Scenario | Detection | Severity | Recovery |
|----|-----------------|-----------|----------|----------|
| F005 | .ctx/ already exists (not --force) | Path.exists() check | LOW | Print ".ctx/ already exists, nothing to do"; exit 0 |
| F006 | Permission denied creating .ctx/ dir | OSError on mkdir | CRITICAL | Print error with path; suggest sudo or different directory |
| F007 | Language detection finds no build files | DetectResult.confidence == 0 | LOW | Generate schema with empty lang; user fills in manually |
| F008 | .gitignore doesn't exist and can't be created | OSError on write | LOW | Print warning; proceed without .gitignore update |
| F009 | .git/hooks/ doesn't exist (bare repo) | FileNotFoundError | LOW | Skip git hook installation; print "no .git directory — git hooks not installed" |

## Extractor Failures

| ID | Failure Scenario | Detection | Severity | Recovery |
|----|-----------------|-----------|----------|----------|
| F010 | Git not installed | subprocess.CalledProcessError or FileNotFoundError | MEDIUM | Skip all git-dependent features (diff, commit detection, resolved issue detection); continue with file-based extraction only |
| F011 | Git command hangs (>5s) | subprocess.TimeoutExpired | MEDIUM | Kill git process; skip git features for this extraction; log "git diff timed out after 5s — skipping" |
| F012 | Shell history file ($HISTFILE) unreadable | PermissionError or FileNotFoundError | LOW | Skip shell_cmds extraction; log "shell history unreadable — skipping shell commands" |
| F013 | Shell history file too large (>10MB) | Size check before read | LOW | Read last 100KB only; log "shell history truncated (10MB limit)" |
| F014 | .session_notes file corrupt (invalid encoding) | UnicodeDecodeError | LOW | Read with errors='replace'; truncate corrupt lines; log "truncated N corrupt lines in .session_notes" |
| F015 | Git repo has no commits (empty repo) | git diff fails on empty repo | LOW | Skip git diff; continue with file scan only |

## Watcher Failures

| ID | Failure Scenario | Detection | Severity | Recovery |
|----|-----------------|-----------|----------|----------|
| F016 | SIGHUP not available (Windows) | AttributeError on signal.SIGHUP | HIGH | Wrap in try/except; fall back to file-polling for session end detection |
| F017 | Watcher fails to start (thread exception) | Thread start exception | MEDIUM | Print warning: "Watcher failed to start — session end won't be auto-detected"; continue without watcher |
| F018 | Watchdog observer fails (inotify limit on Linux) | OSError from watchdog | MEDIUM | Print "file watching limit reached — try: sudo sysctl -w fs.inotify.max_user_watches=65536"; fall back to polling |
| F019 | .commit_hook file already exists at start | File exists on watcher start | LOW | Delete stale .commit_hook; start fresh |
| F020 | Multiple session end triggers fire simultaneously | Multiple callbacks within debounce window | MEDIUM | Debounce: ignore triggers if save is already in progress (save_in_progress flag) |

## Verifier Failures

| ID | Failure Scenario | Detection | Severity | Recovery |
|----|-----------------|-----------|----------|----------|
| F021 | No TTY available (CI, pipe) | sys.stdout.isatty() returns False | LOW | Auto-confirm silently; log "auto-confirmed (non-TTY mode)" |
| F022 | $EDITOR not set and no terminal editor found | All editor options exhausted | LOW | Fall back to nano; if nano not found, skip edit; print "no editor available — skipping edit" |
| F023 | Verify timeout (no user input) | Time elapsed > verify_timeout_seconds | LOW | Auto-confirm; print "auto-confirmed after N seconds" |
| F024 | User-edited YAML invalid after edit | YAML parse error on re-read | MEDIUM | Re-open editor; print "YAML invalid — please fix and save" |
| F025 | User-edited YAML exceeds budget after edit | Token count > hard_limit | MEDIUM | Re-open editor; print "context exceeds token budget — shorten and save" |

## Save & History Failures

| ID | Failure Scenario | Detection | Severity | Recovery |
|----|-----------------|-----------|----------|----------|
| F026 | File locked by another process (Windows) | OSError on write | HIGH | Retry 3x with 100/200/400ms backoff; if still locked, preserve data in .pending_verify; print "save blocked — data preserved for next session" |
| F027 | Disk full during save | OSError (errno.ENOSPC) | CRITICAL | Print "disk full — session data preserved in .pending_verify"; do NOT overwrite existing session.yaml |
| F028 | History directory missing | FileNotFoundError | LOW | Recreate history/ directory; log "recreated missing history/ directory" |
| F029 | Prune deletes last remaining snapshot | HistoryManager detects only one snapshot | LOW | Last snapshot is never pruned regardless of age; enforce in HistoryManager.prune() |

## MCP Server Failures

| ID | Failure Scenario | Detection | Severity | Recovery |
|----|-----------------|-----------|----------|----------|
| F030 | httpx not installed | ImportError | LOW | Print "Install httpx for MCP server: pip install ctxpack[mcp]"; suggest using stdout injection mode instead |
| F031 | Port 6754 already in use | OSError on socket bind | LOW | Print "Port 6754 in use. Specify --port or kill the existing process" |
| F032 | MCP request malformed | JSON parse error | LOW | Return 400 Bad Request with error message |
| F033 | MCP server receives request before session start | compiler raises SchemaError | MEDIUM | Return 503 with message "session not started — run /ctxpack first" |

## Session & Lifecycle Failures

| ID | Failure Scenario | Detection | Severity | Recovery |
|----|-----------------|-----------|----------|----------|
| F034 | .ctx/ directory missing on session start | Path.exists() returns False | LOW | Print ".ctx/ not found — run 'ctxpack init' first"; exit 0 |
| F035 | Concurrent ctxpack processes (two terminals) | .session_start already exists and _started is False for new process | MEDIUM | Print "Session already active in another terminal"; warn and continue |
| F036 | atexit handler + watcher callback race | Both call _on_session_end | HIGH | Use _save_in_progress flag; second call is no-op |
| F037 | .pending_verify stale (>24h old) | mtime check on session start | LOW | Delete stale .pending_verify; log "cleaned stale pending verify (>24h old)"; continue without deferred verify |
| F038 | .yaml.tmp exists at session start (from previous crash) | Glob check on start | LOW | Check mtime vs session.yaml; if older, delete; if newer, attempt recovery; log "recovered from interrupted save" |
| F039 | Schema references files outside repo root (path traversal) | Path resolution check | CRITICAL | Reject schema; print "absolute paths not allowed in schema.ctx.yaml — all paths must be relative to repo root" |
