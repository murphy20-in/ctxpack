# ctxpack Usage Guide: Before, During & After AI Sessions

## Quick Reference

```
BEFORE AI SESSION  →  ctxpack init (first time only) → ctxpack
DURING AI SESSION  →  ctxpack note "..." → ctxpack save
AFTER AI SESSION   →  ctxpack save → ctxpack status
```

---

## Detailed Workflow

### One-Time Setup

```bash
# 1. Install ctxpack
cd /home/kaarthikeya/ctxpack/codebase
pip install -e .

# 2. Install shell dispatch (enables /ctxpack alias)
ctxpack install-shell

# 3. Inside your project, scaffold .ctx/
cd /home/kaarthikeya/game-project
ctxpack init

# What this creates:
#   .ctx/schema.ctx.yaml    — project metadata (committed)
#   .ctx/session.yaml       — session context (gitignored)
#   .ctx/config.yaml        — token budget, watcher, session settings
#   .ctx/history/           — session snapshot archive
#   .ctxignore              — ignore patterns for context extraction
#   .git/hooks/post-commit  — auto-triggers save on commit
```

---

### Before Starting an AI Session

```bash
cd /home/kaarthikeya/game-project

# Inject context into the current terminal
ctxpack

# Or use the shell alias (after install-shell)
/ctxpack

# Output appears as:
# --- ctxpack context ---
# # Project context [ctxpack] — 12/800 tok
# # identity: project: game-project | domain: unknown | lang: unknown
# --- end context ---
```

> **Note:** The first time you run this after init, the context will be thin (12 tokens).
> This is normal — ctxpack hasn't learned your project yet. Context grows with usage.

**To inject context into a file (for AI tools that read from files):**
```bash
ctxpack --emit file
# Writes to .ctx/.injected_context
```

**To suppress output:**
```bash
ctxpack --quiet
```

---

### During an AI Session

```bash
# Add a note about what you're working on
ctxpack note "Refactoring collision system to fix game-over trigger on enemy ramming"

# Check current session status
ctxpack status
# Shows: project name, domain, languages, session number, token count, watcher status

# Run an audit to see what ctxpack knows
ctxpack audit
# Shows token breakdown by section, stale files, resolved issues

# Compile context manually (to see what would be injected)
ctxpack compile --emit yaml
# Shows the full YAML context block with token counts
```

---

### After an AI Session (Saving Context)

```bash
# Save the session context
ctxpack save

# If running interactively, a TUI verify prompt appears:
# ┌─ ctxpack — session ended ── 50/800 tok ─┐
# │ Session #2                              │
# │ Project: game-project                   │
# │ Task: Refactoring collision system      │
# │ Files: 3                                │
# │ Issues: 1                               │
# │ Notes: 1                                │
# │                                          │
# │ Changes: +2 files, -1 files              │
# └──────────────────────────────────────────┘
# [c]onfirm [e]dit [s]kip [?]help

# Press 'c' to confirm and save
# Press 'e' to edit the context YAML in $EDITOR before saving
# Press 's' to skip (don't save this session)
```

> **IMPORTANT - BUG WARNING:** Currently `ctxpack save` loses task and known_issues data
> because `_on_session_end()` reads these from schema.ctx.yaml (which is never updated).
> See [CONTEXT_LOSS_ROOT_CAUSE.md](./CONTEXT_LOSS_ROOT_CAUSE.md) for the fix plan.
>
> **WORKAROUND until fix is applied:**
> After `ctxpack save`, press `e` to edit, manually fill in `context.task` and
> `context.known_issues`, save the file. This preserves context for the next session.

---

### Starting the Next AI Session

```bash
# In a fresh terminal, navigate to the project
cd /home/kaarthikeya/game-project

# Run ctxpack to inject previous session context
ctxpack

# Expected output (after fix — currently shows only identity):
# --- ctxpack context ---
# # Project context [ctxpack] — 50/800 tok
# # identity: project: game-project | domain: unknown | lang: unknown
# # constraints: ...
# # task: Fixed game-over not triggering when player dies
# # known_issues: Death by enemy collision did not trigger GAME_OVER...
# # active_files: js/gameEngine.js
# # active_files: js/player.js
# # active_files: js/ui.js
# --- end context ---
```

---

### Checking History & Restoring Snapshots

```bash
# List all saved session snapshots
ctxpack history
# ┌──────── Session History ────────┐
# │ Date               Pinned      │
# │ 2026-05-24 12:00   no          │
# │ 2026-05-22 11:05   no          │
# └─────────────────────────────────┘

# Restore a previous snapshot
ctxpack restore 2026-05-22_110552
# Restores session.yaml from history

# Prune old sessions (keep last N days)
ctxpack prune --days 7
```

---

### Watching (Daemon Mode)

```bash
# Start the file watcher (detects session end by idle timeout)
ctxpack watch
# Watcher runs in foreground. Ctrl-C to stop.
# Triggers save when no file changes for idle_minutes (default: 30)
```

---

### Manual Context Compilation

```bash
# Emit context as YAML
ctxpack compile --emit yaml

# Emit as a system prompt (for AI tools)
ctxpack compile --emit system

# Emit as MCP protocol response
ctxpack compile --emit mcp

# Override token budget
ctxpack compile --budget 400

# Write to file instead of stdout
ctxpack compile --out /tmp/ctxpack_context.yaml
```

---

## Expected State After Each Command

### After `ctxpack init`
```
.ctx/schema.ctx.yaml:  task='', lang=['unknown'], known_issues=[]
.ctx/session.yaml:     task='', active_files=[], known_issues=[]
.ctx/session_start:    (does not exist yet)
```

### After `ctxpack` (start)
```
.ctx/session_start:    2026-05-24T12:00:00.000000+00:00
(params unchanged — schema and session not modified)
```

### After `ctxpack save` (with fix applied — see root cause doc)
```
.ctx/history/2026-05-24_120000.yaml:  full snapshot
.ctx/session.yaml:     task='Fixed game-over...', active_files=['js/gameEngine.js',...]
.ctx/schema.ctx.yaml:  known_issues=['Death by enemy collision...']  (updated)
```

### After `ctxpack restore 2026-05-22_110552`
```
.ctx/session.yaml:  restored to 2026-05-22 snapshot
```

---

## Troubleshooting

| Symptom | Likely Cause | Fix |
|---------|-------------|-----|
| `No .ctx/ found` | Not initialized | Run `ctxpack init` |
| Only 12-token identity shown | Context loss bug | See root cause doc; use `e` edit workaround |
| `ctxpack` not found as command | Shell not installed | Run `ctxpack install-shell` |
| No git diff in extracted context | No `.session_start` or no commits since | Work on files, make commits |
| Verifier hangs | Non-interactive TTY | Set `auto_confirm: true` in config.yaml |
