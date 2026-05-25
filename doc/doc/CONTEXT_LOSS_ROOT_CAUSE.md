# ctxpack Context Loss: Root Cause Analysis & Fix Plan

**Issue:** ctxpack produces a context block with only ~12 tokens (identity section only)
instead of the full enriched context on session save + restore cycle.

**Observed sympton:** AI session receives:
```
# Project context  — 12/800 tok
# identity: project: game-project | domain: unknown | lang: unknown
```
Session data with task, files, and known_issues is present in session.yaml but never
makes it into the compiled context during `ctxpack start`.

---

## Root Cause

### The `_on_session_end` save flow uses stale schema fields instead of preserving prior context

In `codebase/ctxpack/session.py`, the `_on_session_end` method constructs the
`SessionContext` (what gets compiled and saved) like this:

```python
# session.py:_on_session_end — BUG LOCATION (lines ~235-245)

session_ctx_input = SessionContext(
    task=self._schema.active_context.task,       # ← BUG 1
    active_files=extracted.changed_files,
    known_issues=self._schema.known_issues,      # ← BUG 2
    notes=extracted.notes,
    git_summary=extracted.git_summary,
    shell_cmds=extracted.shell_commands,
)
```

The same pattern repeats when the `SessionCtx` is constructed for persistence:

```python
# session.py:_on_session_end — BUG LOCATION 2 (lines ~260-270)

session_ctx = SessionCtx(
    ...
    context=SessionContext(
        task=self._schema.active_context.task,       # ← BUG 3 (duplicate)
        active_files=extracted.changed_files,
        known_issues=self._schema.known_issues,      # ← BUG 4 (duplicate)
        ...
    ),
)
```

**Why these are bugs:**

1. **`task` is always empty.** `self._schema` is loaded once from `.ctx/schema.ctx.yaml`,
   which is created by `init` with `active_context.task: ''`. No code EVER writes
   back to schema.ctx.yaml. So `self._schema.active_context.task` is ALWAYS an empty
   string — regardless of what the user worked on.

2. **`known_issues` is always empty.** Same problem. `schema.known_issues` starts as `[]`
   in init and is never updated.

3. **Extractor output is wasted.** `ContextExtractor.extract()` returns `detected_errors`
   (errors found in git diffs) and `annotations` (from `@ctx:` comments), but these
   are NEVER fed into `known_issues` or `task`.

4. **Previous session context is ignored.** The previous `session.yaml` may have had a
   `task` field populated (e.g., via verifier `[e]` edit), but `_on_session_end` doesn't
   load it.

### The start flow confirms the damage

In `SessionManager.start()`:

```python
# session.py:start()

session = self._load_session(repo_path)   # loads session.yaml → SessionCtx
session_ctx = SessionContext()
if session:
    session_ctx = session.context          # SessionCtx.context (SessionContext)
compiled = compile_context(self._schema, session_ctx, self._config)
```

And in `compiler.py:make_sections()`:

```python
task = schema.active_context.task or session_ctx.task or ""
#   schema.task = '' (falsy) → fallback to session_ctx.task
#   session_ctx.task = '' (saved by buggy _on_session_end)
#   → result: ''

known_issues = session_ctx.known_issues or schema.known_issues
#   session_ctx.known_issues = [] (saved by buggy _on_session_end)
#   schema.known_issues = []
#   → result: []
```

Result: only the `identity` section (priority 1, never droppable) passes the empty-check
and makes it into the output. Token count: 12 for "project: game-project | domain:
unknown | lang: unknown".

### The full failure chain

```
ctxpack init
  └─> schema.ctx.yaml:  task='', known_issues=[]

User runs /ctxpack → start()
  └─> loads schema (task='', known_issues=[])
  └─> loads session.yaml (empty/initial)
  └─> compiles: only identity (12 tok) → ✓ correctly thin for fresh project
  └─> Writes .session_start

User works, makes changes...

User runs ctxpack save → _on_session_end("explicit")
  └─> extractor runs: detects changed files, notes, errors ✓
  └─> BUT SessionContext built from schema.task (''), schema.known_issues ([])
  └─> compiles → 12 tokens (only identity + changed files)
  └─> saves session.yaml with empty task and known_issues  ✗ BUG

Next AI session: /ctxpack → start()
  └─> loads schema (task='', known_issues=[])
  └─> loads session.yaml (task='', known_issues=[])  ← saved WRONG
  └─> compiles: only identity (12 tok)  ✗ STILL THIN
```

### Why the session.yaml I inspected had populated data

The session.yaml at `/home/kaarthikeya/game-project/.ctx/session.yaml` showed:

```yaml
context:
  task: 'Fixed game-over not triggering...'
  known_issues: ['Death by enemy collision...']
  active_files: ['js/gameEngine.js', 'js/player.js', 'js/ui.js']
```

This data was NOT written by the `_on_session_end` code path. It must have been created
via the verifier's `[e]`dit option (which opens `$EDITOR` with the YAML dump), or by
manual editing of the YAML file. The verifier's `_open_editor` saves the user-edited
`SessionCtx`, which is the only code path that can produce a session.yaml with populated
task/known_issues fields.

This means the data was entered manually by the user at some point, confirming the
automated flow never populates these fields.

---

## Fix Plan

### Fix 1: `_on_session_end` must preserve context from previous session

**File:** `codebase/ctxpack/session.py`
**Method:** `SessionManager._on_session_end()`
**Lines:** ~234-275

**Current (broken):**
```python
session_ctx_input = SessionContext(
    task=self._schema.active_context.task,
    ...
    known_issues=self._schema.known_issues,
    ...
)
```

**Fixed:**
```python
# Load previous session to carry forward task and known_issues
previous_session = self._load_session(self._repo_path)
previous_ctx = previous_session.context if previous_session else None

session_ctx_input = SessionContext(
    task=(
        self._schema.active_context.task
        or (previous_ctx.task if previous_ctx else None)
        or ""
    ),
    active_files=extracted.changed_files,
    known_issues=(
        list(extracted.detected_errors or [])
        + (previous_ctx.known_issues if previous_ctx else [])
        + (self._schema.known_issues or [])
    ),
    notes=extracted.notes,
    git_summary=extracted.git_summary,
    shell_cmds=extracted.shell_commands,
)
```

The same merge logic must be applied to the `SessionCtx(... context=SessionContext(...))`
block that follows (around lines 260-270 in the current code).

### Fix 2: `_on_session_end` must update schema.ctx.yaml with new context

Currently the schema file is NEVER written to after init. This means even if Fix 1 is
applied, the schema's `active_context.task` and `known_issues` remain stale. While the
compile fallback chain (`schema.task or session.task or ""`) would pick up session data,
it's better to keep the schema in sync.

**Add after save:**
```python
# Update schema with latest context
self._schema.active_context.task = (
    self._schema.active_context.task
    or (previous_ctx.task if previous_ctx else None)
    or ""
)
self._schema.known_issues = merged_known_issues  # from above
self._save_schema(self._repo_path)  # write back to schema.ctx.yaml
```

Where `_save_schema` is a new method:
```python
def _save_schema(self, repo_path: Path) -> None:
    schema_path = repo_path / DOT_CTX_DIR / SCHEMA_FILENAME
    schema_path.write_text(
        yaml.dump(self._schema.model_dump(), default_flow_style=False, sort_keys=False)
    )
```

### Fix 3: Extractor's `detected_errors` → `known_issues` pipeline

The extractor already scans git diffs for `Error:`, `Exception:`, `FAIL` patterns and
returns them in `ExtractResult.detected_errors`. Fix 1 above  pipes this into
`known_issues`. No changes needed in extractor.py.

### Fix 4: Extractor's `annotations` from `@ctx:` comments

The extractor parses `@ctx:` annotations from the first 30 lines of changed files but
these are currently discarded. They could be appended to `notes`:

```python
notes=extracted.notes + [
    f"{a['file']}: {a['annotation']}" for a in extracted.annotations
],
```

### Fix 5: `ctxpack note` should update schema task if task is empty

Currently `ctxpack note <text>` appends to `.ctx/.session_notes` (a temp file).
If the user writes a task description via notes, it could auto-populate the schema:

```python
# In note command handler or in extraction:
if not self._schema.active_context.task and extracted.notes:
    self._schema.active_context.task = extracted.notes[0]
    self._save_schema(self._repo_path)
```

(Optionally — this changes CLI behavior; gauge user preference first.)

---

## Corrected End-to-End Flow

```
ctxpack init
  └─> schema.ctx.yaml:  task='', known_issues=[]

First session: /ctxpack → start()
  └─> thin context (normal for fresh project)
  └─> writes .session_start

User works, makes changes...

ctxpack save → _on_session_end("explicit")
  └─> extractor: changed_files, detected_errors, notes, etc.
  └─> previous session: nothing (first save)
  └─> task: schema.task or previous.task or "" → "" (still empty first time)
  └─> known_issues: detected_errors + previous + schema → [errors from extractor]
  └─> compiles: identity + detected_errors + changed_files → ~50-80 tokens
  └─> SAVES schema.ctx.yaml with updated known_issues ← FIX 2
  └─> saves session.yaml with populated data ← FIX 1

User adds a note: ctxpack note "Refactoring collision system"
  └─> writes .session_notes

Second session: /ctxpack → start()
  └─> loads schema (known_issues populated from Fix 2)
  └─> loads session.yaml (context preserved from Fix 1)
  └─> task: schema.task or session.task → still empty if task never set
  └─> known_issues: session.known_issues or schema.known_issues → POPULATED ✓
  └─> compiles: identity + known_issues + files → ~50+ tokens ✓

User works more, makes progress...

ctxpack save → _on_session_end("explicit")
  └─> extractor finds new errors
  └─> previous session has known_issues from last save
  └─> known_issues: new_errors + old_known_issues → CONTEXT GROWS ✓
  └─> saves with full context

Third session: /ctxpack → start()
  └─> rich context with task, known_issues, active files ✓
```

---

## Summary

| # | File | Bug | Fix |
|---|------|-----|-----|
| 1 | `session.py:_on_session_end` | `task` sourced from stale schema only | Merge: schema → previous session → empty fallback |
| 2 | `session.py:_on_session_end` | `known_issues` sourced from stale schema only | Merge: extractor detected_errors + previous session + schema |
| 3 | `session.py:_on_session_end` | `SessionCtx.context` uses same stale schema | Apply same merge logic |
| 4 | `session.py` | Schema never updated after init | Add `_save_schema()` called after save |
| 5 | `extractor.py` | `detected_errors` and `annotations` discarded | Already piped via Fix 1 & 2 (no extractor changes needed) |

**Impact severity:** CRITICAL — The core context-preservation loop is broken.
Every `ctxpack save` produces a session.yaml with empty task and known_issues.
Every `ctxpack` restore sees only the identity section.
