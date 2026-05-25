# ctxpack — .ctx Artifact Lifecycle

## Artifact Lifecycle Table

| File | Owner | Readers | Atomicity Required | Recovery on Corruption | Deletion Semantics | Corruption Behavior |
|------|-------|---------|--------------------|------------------------|--------------------|--------------------|
| schema.ctx.yaml | Human (author) | compiler, extractor, verifier | No (human-edited) | Re-create from git checkout of committed version | Manual human deletion only (but is in git) | Pydantic ValidationError on load; print field-level error message; do NOT continue |
| session.yaml | ctxpack (auto-managed) | compiler, session, verifier | YES (tmp + fsync + rename) | Previous session available in history/ archive; continue with empty session | Auto-overwritten on every save; manual deletion creates fresh start | Move to .ctx/session.yaml.corrupted; log warning; continue with empty session |
| config.yaml | Human (author) | compiler, verifier, watcher | No (human-edited) | Use built-in defaults defined in config.py | Manual human deletion only | Use Config() defaults entirely; log "config.yaml corrupt — using defaults" |
| history/YYYY-MM-DD_HHmm.yaml | ctxpack (auto-managed) | history, session | YES (tmp + fsync + rename) | Never deleted unless explicitly pruned; restore falls back to next-closest | Auto-pruned by age (config.session.history_keep_days); last snapshot never pruned | Skip corrupt entry; log "history/<file>.yaml corrupt — skipping"; continue |
| .session_start | ctxpack (temp) | extractor, session | No | Recreated on next /ctxpack start | Deleted on successful save | Delete and recreate on next /ctxpack; no data loss |
| .session_notes | ctxpack (temp) | extractor | No | Content consumed by extractor on save; partial content still captured | Deleted after successful save (post-extraction) | Best-effort parse; truncate lines with invalid encoding; log "truncated N corrupt lines in .session_notes" |
| .pending_verify | ctxpack (temp) | session, verifier | YES | Preserved across crashes and power loss; max age 24h before auto-cleanup | Deleted after verify shown or on start if stale (>24h old) | YAML parse error → delete stale file; continue with fresh extraction |
| .commit_hook | ctxpack (temp) | watcher | No | Always recreatable on next git commit (empty file) | Deleted on session save | Re-create on next git commit; no data loss |
| .saving | ctxpack (temp) | watcher | No | Stale .saving cleaned on next session start | Deleted after save completes | Clean on next session start; log "cleaned stale .saving flag" |
| .injected_context | ctxpack (temp) | Claude Code (via --context-file flag) | No | Regenerated on next /ctxpack command | Deleted on session save | Regenerate on next /ctxpack; no data loss |
| .watcher_heartbeat | ctxpack (temp) | watcher, status (status command) | No | Restarted on next session start | Deleted on session end | Stale heartbeat (>60s old) → print "watcher may not be running" in status output |

## Atomic Write Pattern

All files marked "YES" in the Atomicity Required column must use this pattern:

```python
from pathlib import Path
import os

def atomic_write(path: Path, content: str) -> None:
    """Write content atomically: tmp file → fsync → rename."""
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(content)
    fd = tmp_path.open()
    os.fsync(fd.fileno())
    fd.close()
    tmp_path.rename(path)
```

## Recovery Summary by Failure Mode

| Failure | Files Affected | Recovery Action |
|---------|---------------|-----------------|
| Power loss during save | session.yaml, history/*.yaml | Atomic write → either fully written or not; .yaml.tmp cleaned on next start |
| Power loss during session | .session_start, .session_notes | .session_start preserved; on next start detect orphaned session → run recovery extraction |
| Crash during verify | .pending_verify | Preserved through crash; loaded on next start for deferred verify |
| Concurrent write | session.yaml | Lock via save-in-progress flag; second writer defers |
| Manual deletion of session.yaml | session.yaml | Fresh start with empty session; previous data available in history/ |
| Corrupted schema.ctx.yaml | schema.ctx.yaml | ValidationError with field details; user must fix manually |
