# PHASE 3 — INVARIANT TEST SYNTHESIS ENGINE

## Overview

**Mode:** TEST
**Purpose:** Generate a complete deterministic test matrix covering happy paths, edge cases, failure scenarios, race conditions, and platform differences. Tests are written BEFORE implementation — they define acceptance criteria.
**Input:** CONTRACT DIGEST (paste from Phase 2 output)
**Output:** TEST MATRIX DIGEST (under 200 tokens)

---

## System Prompt

```
[MASTER SYSTEM PROMPT — paste from MASTER_SYSTEM_PROMPT.md]
[CONTRACT DIGEST — paste the CONTRACT DIGEST block from Phase 2 output]

CURRENT MODE: TEST

You are operating in TEST mode in the Invariant Test Synthesis Engine phase.
You may ONLY write pytest tests, fixtures, and mocks. You may NOT write implementation code.
```

---

## GOAL

Write a complete, deterministic test suite for ctxpack that will validate every contract, every invariant, every edge case, and every failure mode defined in the specifications. Every test must be runnable with `pytest tests/ -v` without any real HOME access, network, or nondeterministic behavior.

---

## RULES

1. **No real HOME access.** Use `tmp_path` fixture for all filesystem operations.
2. **No network calls.** No HTTP requests, no remote git operations.
3. **No nondeterministic timestamps.** Use `datetime(2026, 1, 1)` or similar fixed values. Freeze `datetime.now()` with `unittest.mock`.
4. **No `random()` unless seeded with a fixed seed.** Prefer deterministic test data generators.
5. **No implementation yet.** Test contracts, not implementations. Use mocks for systems that don't exist yet.
6. **Every test function has a single assertion.** One logical check per test. Use parametrize for variations.
7. **Test names describe the scenario.** `test_compile_drops_lowest_priority` not `test_compile_3`.
8. **Fixtures are deterministic.** No fixture should produce different data on different runs.

---

## DELIVERABLES

### Test Structure

```
tests/
├── conftest.py              # Shared fixtures
├── test_models.py           # SchemaCtx + SessionCtx Pydantic validation
├── test_compiler.py         # ContextCompiler compilation + eviction
├── test_compiler_edge_cases.py  # Edge cases: empty schema, unicode, overflow
├── test_init.py             # Init engine: scaffold, language detection
├── test_extractor.py        # ContextExtractor: git, annotations, shell
├── test_watcher.py          # SessionWatcher: trigger detection
├── test_verifier.py         # SessionVerifier: confirm/edit/skip/timeout
├── test_history.py          # HistoryManager: save/restore/prune/pin
├── test_session.py          # SessionManager: start flow, drift
├── test_mcp.py              # MCPServer: endpoints
├── test_audit.py            # AuditEngine: breakdown, stale detection
├── test_integration.py      # End-to-end: init → work → save → restore
├── fixtures/
│   ├── schema_valid.yaml    # Valid schema.ctx.yaml fixture
│   └── schema_invalid.yaml  # Invalid schema (missing required fields)
```

### Test Requirements by Module

#### test_models.py — Pydantic Contract Validation
- `test_schema_valid_full`: All fields populated → valid
- `test_schema_valid_minimal`: Only required fields → valid
- `test_schema_invalid_missing_name`: Missing required field → ValidationError
- `test_schema_invalid_empty_lang`: Empty lang list → ValidationError
- `test_session_valid_full`: All fields populated → valid
- `test_session_token_count_negative`: Negative token_count → ValidationError
- `test_session_project_id_short`: sha256[:8] → exactly 8 chars
- `test_constraints_default_factory`: Never/always default to [] not None
- `test_notes_too_long`: Note > 500 chars → ValidationError

#### test_compiler.py — Context Compilation
- `test_compile_within_budget`: Full context with 800 token budget → total_tokens <= 800
- `test_compile_drops_lowest_priority`: Context over budget → shell_cmds dropped first
- `test_compile_never_drops_identity`: Even with tiny budget → project fields always present
- `test_compile_never_drops_constraints`: Constraints section never dropped
- `test_compile_never_drops_task`: active_context.task never dropped
- `test_compile_sections_ordered`: Kept sections in priority order
- `test_emit_yaml`: Valid YAML string output
- `test_emit_system_prompt`: Correct format, starts with "# Project context"
- `test_emit_mcp_response`: Valid JSON dict
- `test_token_counting`: Known string → known token count (test with tiktoken)

#### test_compiler_edge_cases.py
- `test_empty_schema`: Minimal schema (name+domain+lang only) → compiles successfully
- `test_unicode_in_constraints`: Emoji/CJK chars counted correctly
- `test_very_long_task`: Task > 200 chars → truncated with "..." in emit
- `test_all_sections_fit`: Schema designed for exactly 799 tokens → compiles within budget
- `test_hard_limit_exceeded`: Schema with constraints alone > hard_limit → ContextTooLargeError
- `test_budget_exactly_hard_limit`: 900 token context → compiles (hard_limit is inclusive)
- `test_empty_optional_fields`: All optional fields None/[] → compiles with only identity

#### test_init.py — Init Engine
- `test_init_empty_repo`: Empty directory → .ctx/ structure created with all files
- `test_init_already_initialized`: Already has .ctx/ → idempotent, no error
- `test_init_python_repo`: pyproject.toml present → lang=[python] in generated schema
- `test_init_node_repo`: package.json present → lang=[javascript] detected
- `test_init_matlab_repo`: *.m files present → lang=[matlab] detected
- `test_init_go_repo`: go.mod present → lang=[go] detected
- `test_init_rust_repo`: Cargo.toml present → lang=[rust] detected
- `test_gitignore_updated`: .ctx/session.yaml added to .gitignore
- `test_config_yaml_created`: Default config.yaml with correct defaults
- `test_git_hook_installed`: post-commit hook created in .git/hooks/
- `test_git_hook_no_git`: No .git directory → warning printed, no error

#### test_extractor.py — Context Extraction
- `test_extract_changed_files`: Mock git diff → changed files list extracted
- `test_extract_annotations`: File with `# @ctx:` in line 5 → annotation captured
- `test_extract_annotations_multiline`: Multiple @ctx: lines → joined with " | "
- `test_extract_annotations_beyond_30_lines`: @ctx: at line 40 → not captured
- `test_extract_notes`: .session_notes file with timestamped entries → notes in SessionCtx
- `test_extract_no_git`: Repo without git → graceful fallback, has_git=False
- `test_extract_git_timeout`: Git hangs → timeout after 5s → skip git features
- `test_git_summarize_diff`: Mock diff output → readable summary string
- `test_extract_shell_history`: Mock $HISTFILE → commands extracted and filtered
- `test_extract_shell_history_unreadable`: Permission denied → silent skip

#### test_watcher.py — Session Watcher
- `test_watcher_idle_trigger`: Simulate file idle timeout → on_end called with "idle"
- `test_watcher_commit_trigger`: Touch .ctx/.commit_hook → on_end called with "commit"
- `test_watcher_explicit_trigger`: Touch .ctx/.saving → on_end called with "explicit"
- `test_watcher_sighup_trigger`: Send SIGHUP signal → on_end called with "sighup"
- `test_watcher_multiple_triggers_debounce`: Two triggers within 5s → only one on_end call
- `test_watcher_stop`: Stop watcher → no more callbacks
- `test_watcher_no_sighup_windows`: Windows → no SIGHUP handler registered
- `test_watcher_heartbeat`: Watcher writes .watcher_heartbeat every 15s

#### test_verifier.py — Verify TUI
- `test_verify_confirm`: Mock keypress 'c' → status=CONFIRMED
- `test_verify_skip`: Mock keypress 's' → status=SKIPPED
- `test_verify_timeout`: No keypress within short timeout → status=CONFIRMED (auto-confirm)
- `test_verify_diff_shown`: previous != extracted → diff lines present in output
- `test_verify_no_diff`: previous == extracted → no diff output
- `test_verify_editor_open`: Mock keypress 'e' → $EDITOR opened
- `test_verify_deferred`: .pending_verify exists → shown before injection
- `test_verify_non_tty_auto_confirm`: isatty()=False → auto-confirm without prompt
- `test_verify_token_color_green`: used < warn_at → green color code
- `test_verify_token_color_yellow`: warn_at <= used < hard_limit → yellow color code

#### test_history.py — History Management
- `test_save_archives_previous`: Old session.yaml → moved to history/
- `test_save_writes_new`: New session.yaml created with current data
- `test_save_atomic`: Partial write → .tmp file cleaned, original unchanged
- `test_restore_exact_match`: Exact date string → correct snapshot restored
- `test_restore_fuzzy_match`: "2025-05-19" → closest snapshot
- `test_restore_no_match`: No snapshot for date → error message
- `test_prune_deletes_old`: Snapshot older than keep_days → deleted
- `test_prune_keeps_pinned`: Pinned old file → not deleted
- `test_prune_keeps_last`: Only one snapshot regardless of age → not deleted
- `test_pin_rename`: File renamed with .PINNED suffix

#### test_session.py — Session Manager
- `test_start_no_ctx`: No .ctx/ directory → friendly message, exit 0
- `test_start_restore`: Valid .ctx/ → context injected
- `test_start_drift_missing_file`: active_file="deleted.py" not on disk → DriftWarning
- `test_start_drift_resolved_issue`: "fix: resolved bug" in git log → DriftWarning
- `test_start_drift_stale_schema`: schema unchanged >7 days → DriftWarning
- `test_start_pending_verify`: .pending_verify exists → deferred verify runs
- `test_start_session_start_written`: .session_start has ISO timestamp
- `test_start_watcher_booted`: Watcher thread started
- `test_start_atexit_registered`: atexit handler registered for save

#### test_audit.py — Audit Engine
- `test_audit_token_breakdown`: All sections listed with token counts
- `test_audit_stale_file`: Deleted file → flagged in stale_files
- `test_audit_resolved_issue`: "fix:" commit matching issue → flagged as resolved
- `test_audit_stale_schema`: Old schema → freshness warning
- `test_audit_dropped_sections`: Sections dropped in last compile → listed

#### test_mcp.py — MCP Server
- `test_mcp_get_context`: GET request → valid context response
- `test_mcp_save_note`: POST note → note appears in .session_notes
- `test_mcp_audit`: GET audit → structured JSON with sections
- `test_mcp_save_session`: POST save → session saved
- `test_mcp_server_startup`: Server starts on configurable port
- `test_mcp_server_port_in_use`: Port taken → graceful error message

#### test_integration.py — End-to-End Flows
- `test_full_init_to_save`: Complete lifecycle: init → work (mock) → extract → compile → verify → save
- `test_full_restore_cycle`: Init → create session → start → verify context injected
- `test_drift_detection_end_to_end`: Init with missing file → drift warning on start
- `test_token_budget_enforced`: Over-budget schema → ContextTooLargeError with message
- `test_note_command`: Add note → extracted in session → saved with context

### conftest.py — Shared Fixtures

```python
import pytest
from pathlib import Path
from datetime import datetime
from ctxpack.models.schema import SchemaCtx, ProjectConfig, Conventions, Constraints, ActiveContext
from ctxpack.models.session import SessionCtx, SessionContext


@pytest.fixture
def tmp_repo(tmp_path: Path) -> Path:
    """Create a temporary repo with .ctx/ directory."""
    repo = tmp_path / "test_repo"
    repo.mkdir()
    (repo / ".ctx").mkdir()
    return repo


@pytest.fixture
def valid_schema() -> SchemaCtx:
    return SchemaCtx(
        project=ProjectConfig(
            name="test-project",
            domain="developer-tooling",
            lang=["python"],
        ),
    )


@pytest.fixture
def full_schema() -> SchemaCtx:
    return SchemaCtx(
        project=ProjectConfig(
            name="test-project",
            domain="developer-tooling",
            lang=["python", "typescript"],
            entry_point="src/main.py",
            description="A test project",
        ),
        conventions=Conventions(
            naming="snake_case",
            patterns=["click-cli", "pydantic-models"],
        ),
        constraints=Constraints(
            never=["hardcode paths", "use os.path"],
            always=["type hints", "docstrings"],
        ),
        active_context=ActiveContext(
            task="Adding feature X",
            files=["src/main.py", "src/utils.py"],
            branch="feature-x",
        ),
        known_issues=["Bug in parser", "Memory leak in watcher"],
        notes=["Need to refactor extractor"],
    )


@pytest.fixture
def valid_session() -> SessionCtx:
    return SessionCtx(
        project_id="a1b2c3d4",
        project_name="test-project",
        saved_at=datetime(2026, 1, 1, 12, 0, 0),
        session_number=1,
        token_count=450,
        context=SessionContext(
            task="Adding feature X",
            active_files=["src/main.py"],
            known_issues=["Bug in parser"],
        ),
    )
```

### coverage_matrix.md

```markdown
# Test Coverage Matrix

## Module Coverage

| Module | Unit Tests | Edge Cases | Failure Tests | Platform Tests | Integration |
|--------|-----------|------------|---------------|----------------|-------------|
| models/schema.py | 4 | 2 | 2 | 0 | 1 |
| models/session.py | 3 | 1 | 1 | 0 | 1 |
| compiler.py | 6 | 5 | 1 | 0 | 2 |
| init.py | 6 | 1 | 2 | 2 | 2 |
| extractor.py | 5 | 2 | 3 | 1 | 1 |
| watcher.py | 5 | 1 | 1 | 2 | 1 |
| verifier.py | 6 | 2 | 1 | 1 | 1 |
| history.py | 5 | 2 | 2 | 0 | 1 |
| session.py | 5 | 1 | 1 | 0 | 1 |
| audit.py | 3 | 0 | 0 | 0 | 0 |
| mcp_server.py | 3 | 1 | 1 | 0 | 0 |

## Coverage by Scenario Type
| Scenario | Count | Priority |
|----------|-------|----------|
| Happy paths | 18 | Must pass |
| Edge cases | 12 | Must pass |
| Corrupted state | 5 | Must pass |
| Race conditions | 3 | Should pass |
| Invalid contracts | 4 | Must pass |
| Partial writes | 2 | Must pass |
| Stale files | 2 | Should pass |
| Drift mismatch | 3 | Must pass |
| Token overflow | 2 | Must pass |
| Missing git | 2 | Must pass |
| Missing TTY | 1 | Must pass |
| Concurrent save | 1 | Should pass |
| Watcher deadlock | 1 | Should pass |
```

---

## OUTPUT FORMAT

Produce the full test directory structure with all test files. Each test file must be complete (imports, fixtures, test functions, assertions). Then produce the TEST MATRIX DIGEST:

```yaml
---TEST MATRIX DIGEST---
total_test_modules: 13
total_test_functions: 73
fixtures_defined: 4
test_categories:
  - unit
  - integration
  - failure
  - platform
  - regression
coverage_scenarios: 13
key_test_decisions:
  - tmp_path for all filesystem tests
  - mock for git/shell operations
  - deterministic timestamps (datetime(2026, 1, 1))
  - no network, no real HOME, no random
  - each test function has single assertion
---END TEST MATRIX DIGEST---
```
