# ctxpack

**Universal session-context manager for LLM-assisted development**

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://python.org)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

ctxpack captures, compresses, and restores project context across LLM coding sessions. One command (`/ctxpack`) handles everything.

## What it does

When working with LLMs on code, context is everything. ctxpack eliminates context loss by tracking your project's state — active files, recent changes, known issues, shell commands — and injecting it as a compact, token-budgeted context block.

## Core loop

1. **`ctxpack init`** — Scaffold `.ctx/` in your repo
2. **`ctxpack`** — Start session, inject saved context into model
3. **Work normally** — ctxpack watches for session end (idle, commit, explicit save)
4. **Verify prompt** — Rich TUI shows what was extracted, asks for confirmation
5. **`ctxpack` next time** — Previous context is restored

> Note: `/ctxpack` requires `ctxpack install-shell`. Use `ctxpack` until then.

## Install

```bash
pip install ctxpack
ctxpack install-shell
```

Then in any repo:

```bash
cd my-project
ctxpack init
ctxpack
```

## Session loop (ASCII)

```
ctxpack            ctxpack save          ctxpack
    │                   │                    │
    ▼                   ▼                    ▼
┌──────┐          ┌─────────┐          ┌─────────┐
│ LOAD │ ──────►  │EXTRACT+ │ ──────►  │ RESTORE │
│      │          │  SAVE   │          │         │
└──────┘          └─────────┘          └─────────┘
```

> `/ctxpack` requires `ctxpack install-shell` first.

## Command reference

| Command | Description |
|---------|-------------|
| `ctxpack` | Start/resume session |
| `ctxpack init` | Scaffold `.ctx/` directory |
| `ctxpack save` | Save current session |
| `ctxpack status` | Show session status |
| `ctxpack audit` | Run context audit |
| `ctxpack compile` | Compile and emit context block |
| `ctxpack note <text>` | Append a note |
| `ctxpack history` | List session snapshots |
| `ctxpack restore [date]` | Restore a snapshot |
| `ctxpack watch` | Start file watcher |
| `ctxpack prune [--days N]` | Prune old history snapshots |
| `ctxpack serve` | Start MCP server |
| `ctxpack install-shell` | Install shell integration |
| `ctxpack --quiet` | Start session without context output |
| `ctxpack --emit file` | Write context to file instead of stdout |

## Token budget

ctxpack uses a 9-level priority system to fit context within a hard limit of 900 tokens. Identity, constraints, and task (priorities 1-3) are never dropped. Lower-priority sections like shell commands are evicted first.

## Configuration

`.ctx/config.yaml`:

```yaml
token_budget:
  reserved: 800
  warn_at: 700
  hard_limit: 900
session:
  auto_confirm: false
  verify_timeout_seconds: 300
  history_keep_days: 30
watcher:
  idle_minutes: 30
```

## License

MIT
