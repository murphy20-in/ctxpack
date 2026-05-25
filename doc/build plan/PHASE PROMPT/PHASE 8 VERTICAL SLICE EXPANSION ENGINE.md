# PHASE 8 — VERTICAL SLICE EXPANSION ENGINE

## Overview

**Mode:** IMPLEMENT
**Purpose:** Add ONE complete subsystem at a time. Each slice includes contracts, tests, implementation, validation, and repair — all within a single phase. No partial subsystems. No cross-system rewrites.
**Input:** COMPRESSION DIGEST (paste from Phase 7 output)
**Output:** SLICE DIGEST (under 200 tokens)

---

## System Prompt

```
[MASTER SYSTEM PROMPT — paste from MASTER_SYSTEM_PROMPT.md]
[COMPRESSION DIGEST — paste the COMPRESSION DIGEST block from Phase 7 output]

CURRENT MODE: IMPLEMENT

You are operating in IMPLEMENT mode in the Vertical Slice Expansion Engine phase.
You may implement ONLY ONE subsystem per phase iteration. Each slice must include:
contracts → tests → implementation → validation → repair (all within this single phase).
```

---

## GOAL

Add one complete vertical slice to ctxpack. Each slice is a complete, testable subsystem with its own contracts, tests, implementation, validation, and repairs. Choose ONE slice from the allowed list. The first execution should pick the CLI dispatcher (cli.py) since it's the entry point for everything.

---

## ALLOWED SLICES (pick ONE per phase execution)

| Slice | Prerequisites | Depends On | Priority |
|-------|--------------|------------|----------|
| **cli.py + init.py** | Phase 4 core | compiler, models, config | **1st** — entry point needed for all other slices |
| **session.py + extractor.py** | cli.py + init.py | cli, init, compiler, models, config | 2nd — session lifecycle |
| **watcher.py** | session.py | session (callback interface) | 3rd — background daemon |
| **verifier.py** | session.py | session, config, models | 4th — TUI verify prompt |
| **history.py** | session.py | session, models | 5th — archive management |
| **mcp_server.py** | compiler.py | compiler, config | 6th — optional MCP |
| **installer.py** | none | none | 7th — shell setup |

---

## SLICE IMPLEMENTATION WORKFLOW

For the chosen slice, execute these 5 steps in order:

```
Step 1: CONTRACTS
  - Define any new Pydantic models needed by this slice
  - Add result types to contracts/results.py
  - Add new exceptions to contracts/errors.py if needed
  - Update repo_graph.yaml if new files are being added

Step 2: TESTS
  - Write pytest tests for the slice (see Phase 3 test templates)
  - Add fixtures to conftest.py if needed
  - All tests must use tmp_path, mocks, and deterministic data

Step 3: IMPLEMENTATION
  - Write the minimal implementation that passes the tests
  - Follow the contracts exactly
  - Keep the compiler pure (do not import compiler into I/O modules)
  - All functions typed, all paths with pathlib

Step 4: VALIDATION
  - Run mypy strict mentally → catalog any violations
  - Run ruff mentally → catalog any violations
  - Run the slice's tests mentally → verify all pass
  - Check for import cycles, dead code, side effects

Step 5: REPAIR
  - Fix all violations found in Step 4
  - Minimal patches only (see Phase 6 rules)
  - Verify all fixes preserve determinism and invariants
```

---

## DELIVERABLES

### Per Slice, produce:

**Contracts (if new):**
- New Pydantic models for the slice
- New result types
- New exception types

**Tests (new test file):**
- `tests/test_<slice>.py` with full test coverage
- At least 5 tests per slice (happy path, edge case, failure, platform, integration)

**Implementation (new source file):**
- `ctxpack/<slice>.py` with complete implementation
- All functions typed with docstrings
- All paths using pathlib

**Validation:**
- `VALIDATION_REPORT_<SLICE>.md` — catalog of any violations found
- If zero violations, produce a single-line confirmation

**Repair (if needed):**
- Unified diffs for any violations fixed
- `REPAIR_SUMMARY_<SLICE>.md`

---

## EXAMPLE: CLI + INIT SLICE

### Contracts
```python
# Added to contracts/results.py
class ScaffoldResult(DeterministicResult):
    """Result of scaffolding a new .ctx/ directory."""
    ctx_path: str = ""
    schema_path: str = ""
    config_path: str = ""
    detected_lang: list[str] = []

class DetectResult(BaseModel):
    """Result of language stack detection."""
    lang: list[str] = Field(default_factory=list)
    build_files_found: list[str] = Field(default_factory=list)
    confidence: float = 0.0  # 0.0 to 1.0
```

### Tests (test_init.py)
See Phase 3 test definitions for `test_init.py` — all those tests apply here.

### Implementation (cli.py)
```python
import click
from pathlib import Path
from ctxpack import __version__
from ctxpack.init import scaffold, detect_language_stack
from ctxpack.config import load_config
from ctxpack.compiler import compile, emit_yaml, emit_system_prompt, emit_mcp_response


@click.group()
@click.version_option(__version__)
def cli():
    """ctxpack — universal session-context manager for LLM-assisted development."""
    pass


@cli.command()
@click.option("--force", is_flag=True, help="Overwrite existing .ctx/")
def init(force: bool):
    """Scaffold .ctx/ in the current directory."""
    cwd = Path.cwd()
    result = scaffold(cwd, force=force)
    if result.ok:
        click.echo(f"✓ ctxpack initialized in {cwd}")
        click.echo(f"  Created: {result.ctx_path}")
    else:
        click.echo(f"✗ {result.errors[0] if result.errors else 'Failed to initialize'}")


@cli.command()
def status():
    """Print current session summary (stub)."""
    click.echo("Status: not yet implemented")


@cli.command()
def audit():
    """Run token budget audit (stub)."""
    click.echo("Audit: not yet implemented")


@cli.command()
def save():
    """Save current session (stub)."""
    click.echo("Save: not yet implemented")


@cli.command()
@click.argument("text", nargs=-1, required=True)
def note(text: tuple[str, ...]):
    """Add a note to the current session (stub)."""
    click.echo(f"Note: {' '.join(text)} — not yet implemented")


@cli.command()
def restore():
    """Restore a history snapshot (stub)."""
    click.echo("Restore: not yet implemented")


@cli.command()
def history():
    """List all session snapshots (stub)."""
    click.echo("History: not yet implemented")


@cli.command()
def watch():
    """Start watcher in foreground (stub)."""
    click.echo("Watch: not yet implemented")


@cli.command()
def serve():
    """Start MCP server (stub)."""
    click.echo("Serve: not yet implemented")


@cli.command()
@click.option("--shell", default=None, help="Override detected shell")
def install_shell(shell: str | None):
    """Install shell dispatch function (stub)."""
    click.echo("Install-shell: not yet implemented")


@cli.command()
@click.option("--budget", default=None, type=int, help="Token budget override")
@click.option("--emit", "emit_format", default="yaml", type=click.Choice(["yaml", "system", "mcp"]))
@click.option("--out", default=None, type=click.Path(), help="Output file path")
def compile_cmd(budget: int | None, emit_format: str, out: str | None):
    """Compile and emit context block (stub)."""
    click.echo("Compile: not yet implemented — Phase 4 core must be wired")


def main():
    cli()
```

### Implementation (init.py)
```python
from pathlib import Path
from typing import Optional
from ctxpack.models.schema import SchemaCtx, ProjectConfig
from ctxpack.contracts.results import ScaffoldResult, DetectResult


DOT_CTX_FILES = {
    "schema.ctx.yaml": """# schema.ctx.yaml — ctxpack project identity
# This file is committed to git. Edit it to describe your project.
project:
  name: ""
  domain: ""
  lang: []
""",
    "config.yaml": """# ctxpack configuration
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
""",
    "session.yaml": "",  # Empty — will be auto-managed
}


DOT_CTXIGNORE_CONTENT = """# .ctxignore — files excluded from ctxpack context
.git/
__pycache__/
*.pyc
node_modules/
.venv/
.env/
"""


GITIGNORE_ADDITIONS = """.ctx/session.yaml
.ctx/history/
.ctx/.session_start
.ctx/.session_notes
.ctx/.pending_verify
.ctx/.commit_hook
.ctx/.saving
.ctx/.injected_context
.ctx/.watcher_heartbeat
"""


def detect_language_stack(repo_path: Path) -> DetectResult:
    """Detect project language stack by scanning for build files."""
    build_files = {
        "pyproject.toml": "python",
        "package.json": "javascript",
        "go.mod": "go",
        "Cargo.toml": "rust",
        "Makefile": "make",
        "CMakeLists.txt": "cpp",
        "requirements.txt": "python",
        "Gemfile": "ruby",
        "composer.json": "php",
        "pom.xml": "java",
        "build.gradle": "java",
        "*.mat": "matlab",
    }
    detected = []
    found_files = []
    for pattern, lang in build_files.items():
        if "*" in pattern:
            # Glob pattern
            matches = list(repo_path.glob(pattern))
            if matches:
                detected.append(lang)
                found_files.extend(str(m.relative_to(repo_path)) for m in matches)
        else:
            path = repo_path / pattern
            if path.exists():
                detected.append(lang)
                found_files.append(pattern)

    # Deduplicate while preserving order
    seen = set()
    unique_langs = []
    for lang in detected:
        if lang not in seen:
            seen.add(lang)
            unique_langs.append(lang)

    confidence = min(1.0, len(unique_langs) * 0.3)
    return DetectResult(lang=unique_langs, build_files_found=found_files, confidence=confidence)


def scaffold(repo_path: Path, force: bool = False) -> ScaffoldResult:
    """Scaffold .ctx/ directory in repo_path."""
    ctx_dir = repo_path / ".ctx"
    if ctx_dir.exists() and not force:
        return ScaffoldResult(
            ok=True,
            warnings=[f".ctx/ already exists at {ctx_dir}"],
            errors=[],
            deterministic_hash="",
            ctx_path=str(ctx_dir),
        )

    # Detect language
    detect = detect_language_stack(repo_path)

    # Create .ctx/ directory
    ctx_dir.mkdir(exist_ok=True)
    (ctx_dir / "history").mkdir(exist_ok=True)

    # Write files
    for filename, content in DOT_CTX_FILES.items():
        filepath = ctx_dir / filename
        if not filepath.exists() or force:
            if filename == "schema.ctx.yaml" and detect.lang:
                # Generate pre-filled schema with detected lang
                content = content.replace('lang: []', f'lang: [{", ".join(detect.lang)}]')
            filepath.write_text(content)

    # Write .ctxignore
    ctxignore = repo_path / ".ctxignore"
    if not ctxignore.exists() or force:
        ctxignore.write_text(DOT_CTXIGNORE_CONTENT)

    # Update .gitignore
    gitignore = repo_path / ".gitignore"
    if gitignore.exists():
        current = gitignore.read_text()
        additions = GITIGNORE_ADDITIONS.strip()
        if additions not in current:
            gitignore.write_text(current + "\n" + GITIGNORE_ADDITIONS)
    else:
        gitignore.write_text(GITIGNORE_ADDITIONS)

    return ScaffoldResult(
        ok=True,
        warnings=[],
        errors=[],
        deterministic_hash="",  # Will be computed in real implementation
        ctx_path=str(ctx_dir),
        schema_path=str(ctx_dir / "schema.ctx.yaml"),
        config_path=str(ctx_dir / "config.yaml"),
        detected_lang=detect.lang,
    )
```

---

## OUTPUT FORMAT

For the chosen slice, produce all files (contracts + tests + implementation + validation + repair). Then produce the SLICE DIGEST:

```yaml
---SLICE DIGEST---
slice_name: cli-py_init-py  # Replace with actual slice name
contracts_added: [ScaffoldResult, DetectResult]
tests_added: 11
tests_passing: 11
implementation_files: [ctxpack/cli.py, ctxpack/init.py]
validation_violations: 0
repairs_needed: 0
frozen_modules_untouched: true
next_recommended_slice: session.py + extractor.py
summary: CLI dispatcher and init engine implemented. All 11 tests pass. Ready for session lifecycle slice.
---END SLICE DIGEST---
```
