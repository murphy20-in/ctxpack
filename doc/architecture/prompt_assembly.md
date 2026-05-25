# ctxpack — Prompt Assembly Pipeline

## Overview

The prompt assembly pipeline is the core orchestration that transforms raw project data (schema + session state + configuration) into a token-budgeted context block injected into the LLM's system prompt. It is a four-stage pipeline: **Load → Compile → Emit → Inject**.

---

## Pipeline Stages

```
  LOAD                  COMPILE                 EMIT                  INJECT
  ─────                 ───────                 ────                  ──────
  schema.ctx.yaml   →   priority sort      →   YAML formatter     →   model system prompt
  session.yaml      →   token counting     →   system prompt fmt  →   MCP tool response
  config.yaml       →   budget enforcement →   MCP JSON format    →   .ctx/.injected_context
  @ctx: annotations →   section eviction   →   (string output)    →   stdout (copy-paste)
```

### Stage 1: Load

All input data is loaded by the caller (SessionManager or CLI) before the compiler is invoked:

```
Input Sources:
├── schema.ctx.yaml  → SchemaCtx (Pydantic model)
├── session.yaml     → SessionCtx (Pydantic model)
├── config.yaml      → Config (dataclass)
└── @ctx: annotations → dict[str, str] (extracted by Extractor)
```

The compiler receives these as in-memory objects only — it never touches the filesystem.

### Stage 2: Compile

The `ContextCompiler.compile()` method performs the core compilation:

```
Step 1: Assemble sections
  Each section has:
  - name: str              (e.g. "identity", "constraints", "task")
  - content: str           (formatted section text)
  - tokens: int            (computed via tiktoken cl100k_base)
  - priority: int          (1 = never drop, 9 = drop first)

Step 2: Priority sort
  sections.sort(key=lambda s: s.priority, reverse=True)
  # Highest priority first

Step 3: Budget check
  total = sum(s.tokens for s in sections)
  while total > budget:
      lowest = sections[-1]  # lowest priority remaining
      if lowest.priority <= 3:
          raise ContextTooLargeError(...)
      sections.pop()
      total -= lowest.tokens

Step 4: Record
  Record which sections were kept and dropped for audit/verify display.
```

### Stage 3: Emit

The compiled context is emitted in one of three formats:

#### YAML Format
```yaml
# ctxpack v{version} — compiled context
identity:
  project: {name}
  domain: {domain}
  lang: [{lang}]
task: "{task}"
constraints:
  never: [{never}]
  always: [{always}]
issues: [{issues}]
files: [{files}]
notes: [{notes}]
git: "{git_summary}"
# tokens: {n}/{budget}
```

#### System Prompt Format
```
# Project context [ctxpack v{version}]
project: {name} | {domain} | {lang joined with +}
task: {task}
constraints:
  never: {never list, semicolon-separated}
  always: {always list, semicolon-separated}
issues: {known_issues, semicolon-separated}
files: {active_files, comma-separated}
notes: {notes, semicolon-separated}
# {n} tokens
```

#### MCP JSON Format
```json
{
  "context": {
    "project": {"name": "...", "domain": "...", "lang": [...]},
    "task": "...",
    "constraints": {"never": [...], "always": [...]},
    "issues": [...],
    "files": [...],
    "notes": [...],
    "git_summary": "..."
  },
  "token_count": 720,
  "budget": 800,
  "sections_dropped": ["shell_cmds"],
  "drift_warnings": []
}
```

### Stage 4: Inject

The emitted string is delivered to the LLM through one of three channels:

| Injection Mode | Mechanism | When Used |
|---------------|-----------|-----------|
| **Claude Code** | Write to `.ctx/.injected_context`, read via `--context-file` | `CLAUDE_CODE=1` env var set |
| **MCP** | Return via `ctxpack_get_context` tool response | MCP server running |
| **Copy-paste** | Print to stdout as formatted block | No detection match (fallback) |

---

## Compilation Algorithm Detail

### Section Priority Table

| Priority | Section | Origin | Drop Behavior |
|----------|---------|--------|---------------|
| **1 (highest)** | `project.name` + `project.domain` + `project.lang` | schema.ctx.yaml | **NEVER DROP** |
| **2** | `constraints.never` + `constraints.always` | schema.ctx.yaml | **NEVER DROP** |
| **3** | `active_context.task` | schema.ctx.yaml / session.yaml | **NEVER DROP** |
| **4** | `known_issues` | session.yaml | Drop oldest entries first |
| **5** | `active_context.files` + `@ctx:` annotations | session.yaml + file scan | Drop entire section if needed |
| **6** | `notes` | session.yaml | Drop entire section if needed |
| **7** | `git_summary` | session.yaml | Drop entire section if needed |
| **8** | `conventions` | schema.ctx.yaml | Drop entire section if needed |
| **9 (lowest)** | `shell_cmds` | session.yaml | **ALWAYS DROP FIRST** |

### Token Counting

```python
import tiktoken

_enc = tiktoken.get_encoding("cl100k_base")

def count_tokens(text: str) -> int:
    return len(_enc.encode(text))
```

- Uses `cl100k_base` encoding (works for all Claude models and GPT-4)
- Each section is counted independently
- Overhead (YAML keys, formatting characters) is counted in a fixed overhead section
- The `emit` methods are pure functions: `(CompiledContext) -> str`

### ContextTooLargeError

Raised when dropping all sections with `priority > 3` still leaves the context over `hard_limit`:

```python
class ContextTooLargeError(Exception):
    """Raised when identity+constraints+task alone exceed the hard limit."""
```

The error message includes:
- Token count of mandatory sections
- Hard limit value
- Suggestion to shorten schema.ctx.yaml constraints or task

---

## Prompt Assembly for the Build Pipeline

The context block assembly for the ctxpack project itself uses the same pipeline:

```
schema.ctx.yaml (ctxpack's own schema)
  ↓
compiler.compile(budget=800)
  ↓
emit_system_prompt()
  ↓
Injected into the model system prompt at each phase's start
```

The MASTER SYSTEM PROMPT is prepended before the compiled context. Together they form the complete system context for any phase in the crescendo chain.

---

## Formatting Rules

1. **No trailing whitespace** on any emitted line
2. **Sections are separated by single blank lines** in YAML and system prompt formats
3. **Dropped sections are recorded** in `CompiledContext.sections_dropped` but not emitted
4. **Token count comment** is always the last line in system prompt format
5. **Drift warnings** are displayed before the context block, not inside it
6. **All strings are UTF-8** — no encoding assumptions
