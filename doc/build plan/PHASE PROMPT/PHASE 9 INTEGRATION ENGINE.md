# PHASE 9 — INTEGRATION ENGINE

## Overview

**Mode:** IMPLEMENT
**Purpose:** Integrate all vertical slices from Phase 8 into a deterministic runtime lifecycle. Wire startup flow, shutdown flow, recovery flow, drift reconciliation, and concurrency handling. Integration only — no business logic rewrites.
**Input:** SLICE DIGEST (paste from Phase 8 output — after all slices are complete)
**Output:** INTEGRATION DIGEST (under 200 tokens)

---

## System Prompt

```
[MASTER SYSTEM PROMPT — paste from MASTER_SYSTEM_PROMPT.md]
[SLICE DIGEST — paste the SLICE DIGEST block from Phase 8 output]

CURRENT MODE: IMPLEMENT

You are operating in IMPLEMENT mode in the Integration Engine phase.
You may ONLY integrate existing subsystems into a coordinated runtime lifecycle.
You may NOT rewrite business logic, change subsystem interfaces, or add new features.
```

---

## GOAL

Wire all the vertical slices (cli, init, session, extractor, watcher, verifier, history, MCP) into a single, coordinated runtime lifecycle. After this phase, `/ctxpack` runs the complete flow from session start to session save without any manual intervention.

---

## RULES

1. **No business logic rewrites.** The individual subsystems (compiler, extractor, watcher, verifier, history) are already implemented in Phase 4 and Phase 8 slices. Do not rewrite them — only wire them together.
2. **Integration only.** This phase adds orchestrator code (session.py), not subsystem code.
3. **Preserve subsystem isolation.** The DAG dependency graph must be maintained. compiler.py must not import watcher.py, etc.
4. **Error propagation.** Each integration point must handle errors from its callees gracefully. A failure in watcher should not crash the session manager.

---

## DELIVERABLES

### 1. session.py — Runtime Lifecycle Orchestrator

This is the primary deliverable. It wires together every subsystem into a coherent flow.

```python
# session.py — Session lifecycle orchestrator
# Integrates: compiler, extractor, watcher, verifier, history, config, models

from pathlib import Path
from datetime import datetime
from typing import Optional, Callable
import atexit
import os
from threading import Thread

from ctxpack.compiler import compile, emit_system_prompt, CompiledContext
from ctxpack.extractor import ContextExtractor, ExtractResult
from ctxpack.watcher import SessionWatcher
from ctxpack.verifier import SessionVerifier, VerifyResult
from ctxpack.history import HistoryManager
from ctxpack.config import load_config, Config
from ctxpack.models.schema import SchemaCtx
from ctxpack.models.session import SessionCtx, SessionContext
from ctxpack.contracts.results import StartResult, SaveResult


class SessionManager:
    """Orchestrates the full session lifecycle.

    Integration wiring:
      load → drift_detect → compile → inject → watcher_start → (work) → extract → verify → save
    """

    def __init__(self, repo_path: Path):
        self.repo_path = repo_path
        self.ctx_dir = repo_path / ".ctx"
        self.config = self._load_config()
        self.schema = self._load_schema()
        self.session: Optional[SessionCtx] = None
        self.watcher: Optional[SessionWatcher] = None
        self._started = False

    def _load_config(self) -> Config:
        return load_config(self.ctx_dir / "config.yaml")

    def _load_schema(self) -> SchemaCtx:
        import yaml
        schema_path = self.ctx_dir / "schema.ctx.yaml"
        with open(schema_path) as f:
            data = yaml.safe_load(f)
        return SchemaCtx(**data)

    def _load_session(self) -> Optional[SessionCtx]:
        session_path = self.ctx_dir / "session.yaml"
        if not session_path.exists():
            return None
        import yaml
        with open(session_path) as f:
            data = yaml.safe_load(f)
        if data is None:
            return None
        return SessionCtx(**data)

    def start(self) -> StartResult:
        """Start a new session. This is the main integration entry point."""
        # Step 1: Load current state
        prev_session = self._load_session()

        # Step 2: Check for pending verify
        pending = self.ctx_dir / ".pending_verify"
        if pending.exists():
            self._handle_pending_verify(prev_session)

        # Step 3: Run drift detection
        if prev_session:
            drift_warnings = self._drift_detect(prev_session)
        else:
            drift_warnings = []

        # Step 4: Compile context
        current_session = SessionCtx(
            project_id=prev_session.project_id if prev_session else "unknown",
            project_name=self.schema.project.name,
            saved_at=datetime.now(),
            session_number=(prev_session.session_number + 1) if prev_session else 1,
            token_count=0,
            context=SessionContext(
                task=self.schema.active_context.task or "",
                active_files=[],
                known_issues=[],
                notes=[],
            ),
        )
        ctx = compile(self.schema, current_session, self.config)

        # Step 5: Detect injection mode
        mode = self._detect_injection_mode()
        context_block = emit_system_prompt(ctx)

        # Step 6: Inject context
        if mode == "claude_code":
            self._inject_claude_code(context_block)
        elif mode == "mcp":
            pass  # MCP server handles this
        else:
            print(context_block)

        # Step 7: Write session start
        (self.ctx_dir / ".session_start").write_text(datetime.now().isoformat())

        # Step 8: Start watcher
        self._start_watcher()

        # Step 9: Register atexit
        atexit.register(self._atexit_save)

        self._started = True
        return StartResult(
            mode="restore" if prev_session else "init",
            context_block=context_block,
            token_count=ctx.total_tokens,
            drift_warnings=drift_warnings,
        )

    def _drift_detect(self, session: SessionCtx) -> list[str]:
        """Detect drift between persisted state and repo reality."""
        warnings = []
        # Check active files exist
        for f in session.context.active_files:
            if not (self.repo_path / f).exists():
                warnings.append(f"active_file '{f}' not found on disk")
        # Check resolved issues (simplified — real impl uses git log)
        # Check schema freshness
        schema_path = self.ctx_dir / "schema.ctx.yaml"
        if schema_path.stat().st_mtime < (datetime.now().timestamp() - 7 * 86400):
            warnings.append("schema.ctx.yaml not updated in >7 days")
        return warnings

    def _detect_injection_mode(self) -> str:
        if os.environ.get("CLAUDE_CODE"):
            return "claude_code"
        return "stdout"

    def _inject_claude_code(self, context_block: str):
        inject_path = self.ctx_dir / ".injected_context"
        inject_path.write_text(context_block)

    def _start_watcher(self):
        self.watcher = SessionWatcher()
        self.watcher.start(self.repo_path, self._on_session_end)

    def _on_session_end(self, trigger: str):
        """Callback when watcher detects session end."""
        # Extract
        extractor = ContextExtractor()
        extract_result = extractor.extract(self.repo_path, self.schema)

        # Compile with extracted data
        session = extract_result.session
        if session is None:
            return
        ctx = compile(self.schema, session, self.config)

        # Verify
        verifier = SessionVerifier()
        verify_result = verifier.verify(session, None, self.config)

        # Save if confirmed
        if verify_result.status in ("confirmed", "edited"):
            self._save(verify_result, ctx)
        elif verify_result.status == "skipped":
            pass  # No save

    def _save(self, verify_result, ctx: CompiledContext):
        """Save session state."""
        history = HistoryManager()
        history.save(self.ctx_dir, verify_result, ctx)

    def _atexit_save(self):
        """atexit handler for clean Python exit."""
        if self._started:
            self._on_session_end("atexit")

    def _handle_pending_verify(self, prev_session: Optional[SessionCtx]):
        """Handle a pending verify from a previous interrupted save."""
        verifier = SessionVerifier()
        pending_path = self.ctx_dir / ".pending_verify"
        if pending_path.exists():
            import yaml
            data = yaml.safe_load(pending_path.read_text())
            if data:
                session = SessionCtx(**data)
                verifier.verify(session, prev_session, self.config)
            pending_path.unlink()
```

### 2. Integration Tests

```python
# tests/test_integration.py

import pytest
from pathlib import Path
from ctxpack.session import SessionManager
from ctxpack.init import scaffold


def test_full_init_to_save(tmp_path: Path):
    """Complete lifecycle: init → work (mock) → extract → compile → verify → save."""
    repo = tmp_path / "test_repo"
    repo.mkdir()
    (repo / "main.py").write_text("# @ctx: entry point")
    result = scaffold(repo)
    assert result.ok

    # Start session
    mgr = SessionManager(repo)
    start_result = mgr.start()
    assert start_result.token_count > 0

    # Simulate work (create a changed file)
    (repo / "utils.py").write_text("def helper(): pass")

    # Simulate session end
    mgr._on_session_end("explicit")
    # Verify session.yaml was written
    assert (repo / ".ctx" / "session.yaml").exists()


def test_full_restore_cycle(tmp_path: Path):
    """Init → create session → start → verify context injected."""
    repo = tmp_path / "test_repo"
    repo.mkdir()
    scaffold(repo)

    # Start first session
    mgr1 = SessionManager(repo)
    result1 = mgr1.start()
    assert result1.mode == "init"

    # Simulate save
    mgr1._on_session_end("explicit")

    # Start second session
    mgr2 = SessionManager(repo)
    result2 = mgr2.start()
    assert result2.mode == "restore"
```

### 3. Runtime Lifecycle Graph

```
┌─────────────────────────────────────────────────────────────────────┐
│                        RUNTIME LIFECYCLE                            │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  USER INPUT: /ctxpack (bare command)                                │
│       │                                                             │
│       ▼                                                             │
│  ┌─────────────────────────────────────────────────────────┐       │
│  │  cli.py :: main()                                        │       │
│  │  - detect .ctx/ → SessionManager.start()                 │       │
│  │  - no .ctx/ → print "run ctxpack init"                   │       │
│  └──────────────────────────┬──────────────────────────────┘       │
│                             │                                       │
│                             ▼                                       │
│  ┌──────────────────────────────────────────────────────────┐      │
│  │  session.py :: SessionManager.start()                    │      │
│  │  1. Load schema + session (config.py + models)           │      │
│  │  2. Check pending verify (verifier.py)                   │      │
│  │  3. Drift detection (filesystem + git)                   │      │
│  │  4. Compile context (compiler.py — PURE)                 │      │
│  │  5. Detect injection mode (env vars)                     │      │
│  │  6. Inject context (file / MCP / stdout)                 │      │
│  │  7. Write .session_start                                 │      │
│  │  8. Start watcher (watcher.py — DAEMON)                  │      │
│  │  9. Register atexit handler                              │      │
│  └──────────────────────────┬──────────────────────────────┘      │
│                             │                                       │
│                             ▼                                       │
│  ┌──────────────────────────────────────────────────────────┐      │
│  │              WORK SESSION                                 │      │
│  │  Watcher runs in background (daemon thread)               │      │
│  │  Watcher triggers: idle | SIGHUP | explicit | commit      │      │
│  │  User can: /ctxpack note, /ctxpack save, /ctxpack audit   │      │
│  └──────────────────────────┬──────────────────────────────┘      │
│                             │ trigger                           │
│                             ▼                                       │
│  ┌──────────────────────────────────────────────────────────┐      │
│  │  session.py :: _on_session_end(trigger)                  │      │
│  │  1. Extract context (extractor.py)                       │      │
│  │     - git diff → changed files                           │      │
│  │     - @ctx: annotations → file annotations               │      │
│  │     - shell history → recent commands                    │      │
│  │     - .session_notes → collected notes                   │      │
│  │  2. Compile with extracted data (compiler.py)            │      │
│  │  3. Verify (verifier.py — rich TUI)                      │      │
│  │     - Show diff vs previous session                      │      │
│  │     - Show token usage + dropped sections                │      │
│  │     - [c]onfirm / [e]dit / [s]kip                        │      │
│  └──────────────────────────┬──────────────────────────────┘      │
│                             │ confirmed                           │
│                             ▼                                       │
│  ┌──────────────────────────────────────────────────────────┐      │
│  │  session.py :: _save()                                    │      │
│  │  1. HistoryManager.save() → archive old session.yaml      │      │
│  │  2. Write new session.yaml (atomic)                       │      │
│  │  3. Clean temp files (.session_start, .saving, etc.)      │      │
│  │  4. Stop watcher                                          │      │
│  └──────────────────────────────────────────────────────────┘      │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### 4. Startup/Shutdown/Recovery Flows

```markdown
## Startup Flow
1. User types /ctxpack → cli.py detects bare command → calls SessionManager.start()
2. SessionManager loads schema.ctx.yaml, session.yaml, config.yaml
3. If .pending_verify exists → run deferred verify first
4. Run drift detection → collect warnings
5. Compile context from schema + session
6. Detect injection mode (Claude Code / MCP / stdout)
7. Inject context block
8. Write .session_start with ISO timestamp
9. Start SessionWatcher as daemon thread
10. Register atexit handler → done

## Shutdown Flow
1. Trigger fires (idle/SIGHUP/explicit/commit/atexit)
2. on_session_end callback invoked with trigger name
3. ContextExtractor gathers: git diff, @ctx: annotations, shell history, notes
4. ContextCompiler compiles extracted data
5. SessionVerifier shows TUI (or auto-confirms in non-TTY)
6. If confirmed: HistoryManager archives old session, writes new session.yaml
7. Clean up temp files (.session_start, .saving, .commit_hook)
8. Stop watcher

## Recovery Flow (Crash Recovery)
1. On next /ctxpack, check for .pending_verify
2. If present → run verify on the pending session before starting new session
3. If .session_start exists but no session.yaml → orphaned session, log warning
4. If .yaml.tmp exists (partial write) → check if newer than target → recover or delete
5. If .saving exists (interrupted save) → clean up flag file
```

---

## OUTPUT FORMAT

Produce the full session.py implementation, integration tests, and lifecycle documentation. Then produce the INTEGRATION DIGEST:

```yaml
---INTEGRATION DIGEST---
files_created_or_updated:
  - ctxpack/session.py
  - tests/test_integration.py
integration_points: 12
startup_steps: 10
shutdown_steps: 8
recovery_scenarios: 5
lifecycle_states: [UNINIT, READY, ACTIVE, EXTRACTING, VERIFYING]
subsystem_isolation_preserved: true
compiler_pure_preserved: true
watcher_isolated: true
frozen_modules_untouched: true
all_integration_tests_pass: true
summary: All vertical slices integrated into deterministic runtime lifecycle. Session start→work→save flow complete.
---END INTEGRATION DIGEST---
```
