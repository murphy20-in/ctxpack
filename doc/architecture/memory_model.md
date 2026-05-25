# ctxpack — Memory Model

## Overview

ctxpack's memory model defines how project context is stored, retrieved, compressed, and evicted across LLM coding sessions. It operates on a three-tier memory architecture analogous to human memory: long-term (schema), short-term (session), and archive (history).

---

## Three-Tier Memory Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   LONG-TERM MEMORY                       │
│              schema.ctx.yaml (human-authored)            │
│                                                          │
│  project identity │ conventions │ constraints            │
│  Committed to git │ Rarely changes │ Source of truth      │
└──────────────────────────┬──────────────────────────────┘
                           │ merged at compile time
┌──────────────────────────▼──────────────────────────────┐
│                   SHORT-TERM MEMORY                      │
│              session.yaml (auto-managed)                 │
│                                                          │
│  current task │ active files │ known issues │ notes      │
│  Gitignored │ Changes every session │ Extracted by AI     │
└──────────────────────────┬──────────────────────────────┘
                           │ archived on save
┌──────────────────────────▼──────────────────────────────┐
│                   ARCHIVE MEMORY                         │
│              .ctx/history/YYYY-MM-DD_HHmm.yaml          │
│                                                          │
│  Timestamped snapshots │ Prunable │ Pinnable             │
│  Gitignored │ Automatic archival │ Fuzzy restore         │
└─────────────────────────────────────────────────────────┘
```

---

## Tier 1: Long-Term Memory — `schema.ctx.yaml`

The schema is the **human-authored project identity**. It changes infrequently and is committed to git so the entire team shares the same project context.

### Schema Fields

| Section | Field | Type | Required | Purpose |
|---------|-------|------|----------|---------|
| `project` | `name` | `str` | ✅ | Project name |
| `project` | `domain` | `str` | ✅ | Domain (e.g., "web-backend", "ml-training") |
| `project` | `lang` | `list[str]` | ✅ | Language stack |
| `project` | `entry_point` | `str` | ❌ | Main entry file |
| `project` | `description` | `str` | ❌ | Brief description (max 100 chars) |
| `conventions` | `naming` | `str` | ❌ | Naming convention |
| `conventions` | `units` | `str` | ❌ | Unit system |
| `conventions` | `patterns` | `list[str]` | ❌ | Design patterns in use |
| `constraints` | `never` | `list[str]` | ❌ | Things the LLM must never do |
| `constraints` | `always` | `list[str]` | ❌ | Things the LLM must always do |
| `active_context` | `task` | `str` | ❌ | Current focus, 1 sentence |
| `active_context` | `files` | `list[str]` | ❌ | Files in active focus |
| `active_context` | `branch` | `str` | ❌ | Current git branch |
| (root) | `known_issues` | `list[str]` | ❌ | Known bugs/issues |
| (root) | `notes` | `list[str]` | ❌ | Freeform notes |

### Example

```yaml
project:
  name: ctxpack
  domain: developer-tooling
  lang: [python]
  entry_point: ctxpack/cli.py
  description: Universal session-context manager for LLM-assisted development

conventions:
  naming: snake_case
  patterns: [click-cli, pydantic-models, rich-tui]

constraints:
  never:
    - hardcode paths
    - use os.path instead of pathlib
    - add dependencies without discussion
  always:
    - type hints on all functions
    - docstrings on all classes
    - atomic writes for all saves
```

---

## Tier 2: Short-Term Memory — `session.yaml`

The session is the **auto-managed runtime state**. It is never hand-written — the extractor produces it, the verifier confirms it, and the compiler consumes it. It is gitignored because it contains user-specific and time-specific state.

### Session Fields

| Field | Type | Source | Purpose |
|-------|------|--------|---------|
| `project_id` | `str` | sha256[:8] of repo path | Unique project identifier |
| `project_name` | `str` | From schema | Project name |
| `saved_at` | `datetime` | System clock | When session was saved |
| `session_number` | `int` | Auto-incremented | Session counter |
| `token_count` | `int` | Compiler output | Tokens used in last compile |
| `context.task` | `str` | Extractor | Current task description |
| `context.active_files` | `list[str]` | Extractor (git diff) | Recently changed files |
| `context.known_issues` | `list[str]` | Extractor + carry-forward | Known bugs |
| `context.notes` | `list[str]` | `/ctxpack note` + extractor | Session notes |
| `context.git_summary` | `str` | GitHelper | Diff summary |
| `context.shell_cmds` | `list[str]` | Shell history | Last 5 meaningful commands |

---

## Tier 3: Archive Memory — `.ctx/history/`

Every time a session is saved, the current `session.yaml` is archived to `.ctx/history/` with a timestamp filename. This provides a versioned history of all project context states.

### Archive Format
```
.ctx/history/
├── 2026-05-19_1432.yaml        ← regular snapshot
├── 2026-05-20_0915.yaml        ← regular snapshot
├── 2026-05-20_1703.PINNED.yaml ← pinned (immune to pruning)
└── 2026-05-21_1100.yaml        ← most recent
```

### Pinning
Pinned snapshots are renamed with a `.PINNED.yaml` suffix. They are immune to automatic pruning, ensuring important context checkpoints are preserved indefinitely.

### Pruning
History is automatically pruned based on `config.yaml → session.history_keep_days` (default: 30 days). The last snapshot is never pruned even if it's older than the threshold.

---

## Token Budget as Memory Constraint

The token budget is the fundamental constraint on ctxpack's memory model. It ensures the emitted context block never exceeds what can fit in an LLM's system prompt without dominating the context window.

### Budget Levels

| Level | Tokens | Purpose |
|-------|--------|---------|
| `warn_at` | 700 | Yellow warning in audit/verify |
| `reserved` | 800 | Default compilation target |
| `hard_limit` | 900 | Absolute maximum — exceeding raises error |

### Default Budget Allocation

```
identity (name + domain + lang):     ~120 tok  → NEVER DROP
constraints (never + always):        ~180 tok  → NEVER DROP
active task:                         ~200 tok  → NEVER DROP
known issues:                        ~160 tok  → drop oldest first
active files + @ctx: annotations:    ~100 tok  → drop if needed
overhead (YAML keys, formatting):     ~40 tok  → fixed cost
─────────────────────────────────────────────
total:                                800 tok  → hard limit: 900
```

---

## Priority-Based Eviction Algorithm

When compiled context exceeds the budget, the compiler drops sections in reverse priority order (lowest priority dropped first):

| Priority | Section | Drop Policy |
|----------|---------|-------------|
| **1 (highest)** | `project.name` + `project.domain` + `project.lang` | **NEVER DROP** |
| **2** | `constraints.never` + `constraints.always` | **NEVER DROP** |
| **3** | `active_context.task` | **NEVER DROP** |
| **4** | `known_issues` | Drop oldest entries first |
| **5** | `active_context.files` + file annotations | Drop if needed |
| **6** | `notes` | Drop if needed |
| **7** | `git_summary` | Drop if needed |
| **8** | `conventions` | Drop if needed |
| **9 (lowest)** | `shell_cmds` | **ALWAYS DROP FIRST** |

### Eviction Logic

```python
# Pseudocode for eviction
sections = sorted(all_sections, key=lambda s: s.priority, reverse=True)
total = sum(s.tokens for s in sections)

while total > budget:
    lowest = sections[-1]  # lowest priority remaining
    if lowest.priority <= 3:
        raise ContextTooLargeError("Identity fields exceed budget")
    sections.pop()
    total -= lowest.tokens
```

---

## @ctx: Annotations — Inline Memory Anchors

Source files can embed context annotations that ctxpack captures during extraction:

```python
# @ctx: entry-point, orchestrates init/save/restore flows
# @ctx: depends on compiler.py and verifier.py
import click
...
```

```matlab
% @ctx: main simulation loop, calls channel_model.m and ris_phase_opt.m
function ris_mimo_ber()
...
```

### Annotation Rules
- Parsed from the **first 30 lines** of each file
- Recognized comment formats: `# @ctx:`, `// @ctx:`, `% @ctx:`
- Multiple `@ctx:` lines in one file are joined with ` | `
- Annotations are included in the `active_files` section of compiled output
- Token cost is counted against the files budget allocation

---

## Drift Detection

Drift occurs when persisted state no longer matches repository reality. ctxpack detects three types:

| Drift Type | Detection | Warning Shown |
|------------|-----------|---------------|
| **Missing file** | `active_files` entry doesn't exist on disk | `⚠ active_file "foo.py" not found on disk` |
| **Resolved issue** | `known_issues` text matches `fix:` or `resolve:` in recent git log | `⚠ issue "sqrt(N) bug" may be resolved` |
| **Stale schema** | `schema.ctx.yaml` not modified in >7 days | `⚠ schema.ctx.yaml not updated in 12 days` |

Drift warnings are displayed at session start and in audit output. They do not block the session — they are informational only.

---

## Memory Lifecycle

```
  Creation          Accumulation        Compression        Eviction         Archival
  ─────────         ────────────        ───────────        ────────         ────────
  /ctxpack init     developer works     compiler runs      over budget?     save session
       │                  │                   │                │                │
       ▼                  ▼                   ▼                ▼                ▼
  schema.ctx.yaml   @ctx: annotations   priority sort    drop lowest     session.yaml
  created           session notes        token count      shell_cmds →    → history/
                    git changes          budget check     conventions →
                    shell commands                        git_summary →
```

1. **Creation**: `ctxpack init` scaffolds `schema.ctx.yaml` with detected defaults
2. **Accumulation**: During a session, context accumulates via git changes, `@ctx:` annotations, `/ctxpack note` commands, and shell history
3. **Compression**: The compiler applies priority-based section ordering and token counting
4. **Eviction**: Sections exceeding the budget are dropped in reverse priority order
5. **Archival**: Confirmed session state is saved to `session.yaml` and archived to `history/`

This lifecycle repeats every session, with the schema providing stable long-term memory and the session providing volatile short-term memory.
