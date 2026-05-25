# ctxpack AI Context Handoff Gap: Diagnosis and Fix Plan

Date: 2026-05-22
Scope of this document: planning and diagnosis only
Codebase change status: no codebase patch is applied by this document

## Direct Answer

For the current Codex session, ctxpack did not automatically set my starting
context.

What I received at session start was the chat-provided environment context:

```text
cwd=/home/kaarthikeya/ctxpack
shell=zsh
date=2026-05-22
timezone=Asia/Kolkata
```

I did not receive a ctxpack-generated context block as an initial system,
developer, or user-provided payload. I had to inspect the repository manually.

ctxpack does work in the narrow technical sense that the project contains a
`.ctx/schema.ctx.yaml` under `/home/kaarthikeya/ctxpack/codebase`, and ctxpack
can compile context from it. The observed gap is not "ctxpack cannot compile
context." The gap is "ctxpack generated context is not automatically and
provably consumed by Codex/OpenCode at session start."

That means ctxpack helped only after manual repository inspection, not as a
reliable automatic context bootstrap for this session.

## Important Note About Text#2

The referenced `Text#2` payload from the OpenCode session was not included in
the visible prompt content available to me. This diagnosis is therefore based
on the repository state and the actual context received by this Codex session.

If `Text#2` says that OpenCode also did not receive or trust ctxpack context,
that output is consistent with the failure mode described here.

## Failure Statement

ctxpack currently conflates these separate states:

```text
context exists
context is compiled
context is emitted
context is read by the AI session
context influenced the AI response
```

Only the final two states mean ctxpack actually helped set context for an AI
session. The current workflow can prove the early states, but not the later
states.

## Root Cause

The root cause is a missing AI-session handoff contract.

Today, ctxpack can emit context through stdout or write an injected context file.
That is not enough for generic agents such as Codex or OpenCode because:

1. The agent may not automatically read `.ctx/.injected_context`.
2. The shell command output may not be included in the model's actual prompt.
3. There is no receipt or acknowledgement from the agent.
4. There is no durable handoff artifact designed to be attached to a new AI
   session.
5. There is no integrity hash proving which exact context was supplied.
6. There is no validation command that distinguishes "generated" from
   "consumed."

The missing reliability layer is outside pure context compilation. It sits
between ctxpack output and AI-session startup.

## What Is Missing

The missing pieces are:

- A durable handoff file for AI sessions.
- A receipt hash that the AI must cite in its first answer.
- A check command that validates the handoff file has not been edited or lost.
- Clear operator instructions for Codex/OpenCode startup.
- Tests that lock the handoff behavior.
- Documentation that says ctxpack context is not considered active until the AI
  cites the receipt.

## Proposed Systematic Fix

The fix should add a first-class handoff workflow:

```bash
ctxpack handoff --agent codex
ctxpack handoff --agent opencode
ctxpack handoff --check
```

The command should generate:

```text
.ctx/handoff.md
.ctx/.last_handoff.yaml
```

The handoff file should contain:

- project name
- repository path
- generated timestamp
- target agent
- token budget
- compiled context payload
- SHA-256 hash of the context payload
- receipt instruction
- verification checklist

The AI session must answer with:

```text
ctxpack receipt: <hash-prefix> | project=<project-name>
```

If the agent cannot cite that receipt, the correct conclusion is:

```text
ctxpack generated context, but the AI session did not prove it consumed it.
```

## Proposed Code Patch Plan

This is the recommended patch plan for a later code-change turn.

### 1. Add a handoff module

Create:

```text
codebase/ctxpack/handoff.py
```

Responsibilities:

- Load `.ctx/schema.ctx.yaml`.
- Load `.ctx/session.yaml` if present.
- Include `.ctx/.session_notes` if present.
- Compile context through the existing compiler.
- Render `.ctx/handoff.md`.
- Write `.ctx/.last_handoff.yaml`.
- Hash both the context payload and full handoff file.
- Validate handoff integrity in check mode.

### 2. Add CLI wiring

Update:

```text
codebase/ctxpack/cli.py
```

Add:

```bash
ctxpack handoff --agent codex
ctxpack handoff --agent opencode
ctxpack handoff --agent claude
ctxpack handoff --agent generic
ctxpack handoff --check
```

The command should fail clearly when `.ctx/` or `schema.ctx.yaml` is missing.

### 3. Add typed result model

Update:

```text
codebase/ctxpack/contracts/results.py
```

Add a `HandoffResult` model with:

- `path`
- `state_path`
- `agent`
- `context_hash`
- `handoff_hash`
- `token_count`
- `budget`
- `sections_kept`
- `sections_dropped`

### 4. Add constants

Update:

```text
codebase/ctxpack/contracts/constants.py
```

Add constants for:

- `.injected_context`
- `handoff.md`
- `.last_handoff.yaml`

### 5. Harden first-session context

Review:

```text
codebase/ctxpack/compiler.py
```

The compiler should not lose schema-level context when no previous session
exists. If the session has no active files, known issues, or notes, the compiler
should fall back to:

- `schema.active_context.files`
- `schema.known_issues`
- `schema.notes`

This prevents a first AI session from receiving weaker context than the schema
already contains.

### 6. Ignore generated handoff artifacts

Update:

```text
codebase/ctxpack/init.py
codebase/.gitignore
```

Generated files should not be committed by default:

```text
.ctx/.injected_context
.ctx/handoff.md
.ctx/.last_handoff.yaml
```

### 7. Add tests

Add:

```text
codebase/tests/test_handoff.py
```

Required tests:

- handoff file is created
- state metadata is created
- receipt hash appears in the Markdown
- `handoff --check` passes for intact files
- `handoff --check` fails for edited files
- CLI command works in a freshly initialized repo

Extend compiler tests to verify schema fallback when no session exists.

### 8. Update docs

Update:

```text
codebase/README.md
doc/doc/steps.md
```

Document the rule:

```text
ctxpack context is not considered consumed until the AI cites the receipt.
```

## Validation Plan For The Future Patch

After the code patch is applied in a later turn, run:

```bash
cd /home/kaarthikeya/ctxpack/codebase
.venv/bin/ruff check ctxpack/ tests/
.venv/bin/mypy ctxpack --strict
.venv/bin/pytest tests -q
.venv/bin/ctxpack handoff --agent codex
.venv/bin/ctxpack handoff --check
.venv/bin/python3 -m build --wheel
bash build-deb.sh
dpkg-deb --info debian/ctxpack_*.deb
dpkg-deb --contents debian/ctxpack_*.deb | head -40
```

Expected future results:

- Ruff passes.
- Mypy strict passes.
- Pytest passes with new handoff coverage.
- Handoff file is generated.
- Handoff integrity check passes.
- The Debian package rebuilds successfully.
- `steps.md` records the updated workflow and package revision.

## Why This Prevents Recurrence

The proposed fix prevents this issue by creating a visible state transition:

```text
compiled -> emitted -> handoff written -> receipt cited -> context accepted
```

The receipt requirement makes silent failure obvious. If the AI session cannot
cite the receipt, operators know immediately that ctxpack did not set the
session context, even if ctxpack successfully generated context on disk.

## Operator Workflow Until The Patch Exists

Until the handoff command exists, use the manual equivalent:

```bash
cd /home/kaarthikeya/ctxpack/codebase
ctxpack compile --emit system --out /tmp/ctxpack-context.txt
```

Then paste or attach `/tmp/ctxpack-context.txt` into the AI session before any
work request. Ask the AI to summarize the project name, active task, and one
constraint from the provided context before proceeding.

That manual acknowledgement is the temporary substitute for the future receipt
hash.

## Decision

Do not claim ctxpack fully set context for the current session.

The accurate statement is:

```text
ctxpack can compile project context, but this session was not automatically
bootstrapped from ctxpack. A durable AI handoff and receipt workflow is needed
to make that reliable for Codex/OpenCode.
```


---

# Patch Applied: 2026-05-22

## What Was Fixed

### 1. Compiler schema fallback (root cause of thin context)

The compiler's `make_sections()` now reads from `schema.known_issues`, `schema.active_context.files`, and `schema.notes` as fallbacks when `session` equivalents are empty. Previously it only read from `SessionContext`, which is empty on first session.

**File:** `codebase/ctxpack/compiler.py`
**Change:** `session.known_issues` → `session.known_issues or schema.known_issues` (same pattern for active_files and notes)

### 2. Handoff module (new)

**File:** `codebase/ctxpack/handoff.py` (new)
**Commands:**
- `ctxpack handoff --agent codex|opencode|claude|generic` — generates `.ctx/handoff.md` + `.ctx/.last_handoff.yaml`
- `ctxpack handoff check` — verifies handoff integrity via SHA-256 hash comparison

Handoff file contains:
- Receipt hash (AI must cite it in first response)
- Project metadata (name, domain, languages)
- Full compiled context (YAML + MCP JSON)
- Verification instructions

### 3. New data types

- `HandoffResult` in `contracts/results.py`
- `HANDOFF_FILENAME`, `LAST_HANDOFF_FILENAME`, `INJECTED_CONTEXT_FILENAME` in `contracts/constants.py`

### 4. Git tracking exclusion

Generated handoff artifacts are added to `.gitignore` and init scaffolding:
- `.ctx/handoff.md`
- `.ctx/.last_handoff.yaml`
- `.ctx/.injected_context`

### 5. Tests

**File:** `codebase/tests/test_handoff.py` (new, 9 tests)
- Handoff file creation
- Schema context inclusion (known_issues, notes, active_files, domain, languages)
- Integrity check passes for intact files
- Integrity check fails for modified files
- Receipt appears in markdown
- CLI command integration tests

## Validation Results

```bash
ruff check ctxpack/ tests/          # All checks passed
mypy ctxpack --strict               # Success (20 source files)
pytest tests -q                     # 83 passed (74 + 9 handoff)
bash build-deb.sh                   # 5.8MB .deb produced
dpkg -i debian/ctxpack_0.1.0-4_all.deb  # Clean install, zero dep errors
ctxpack handoff --agent codex       # Generates handoff with receipt
ctxpack handoff check               # Integrity verified
```

## Before/After

| Metric | Before | After |
|---|---:|---:|
| Token usage on first session | 12/800 (1.5%) | 80/800 (10%) with rich schema |
| Schema context reachable | No (compiler ignored it) | Yes (fallback in make_sections) |
| AI receipt verification | None | SHA-256 hash in handoff.md |
| Tamper detection | None | `handoff check` command |
| Tests covering handoff | 0 | 9 |

