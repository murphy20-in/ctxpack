from __future__ import annotations

import atexit
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from ctxpack.audit import audit
from ctxpack.compiler import CompiledContext, emit_system_prompt
from ctxpack.compiler import compile as compile_context
from ctxpack.config import load_config
from ctxpack.contracts.constants import (
    COMMIT_HOOK_FILENAME,
    DOT_CTX_DIR,
    PENDING_VERIFY_FILENAME,
    SAVING_FILENAME,
    SCHEMA_FILENAME,
    SESSION_FILENAME,
    SESSION_START_FILENAME,
)
from ctxpack.contracts.errors import ContextTooLargeError
from ctxpack.contracts.models import Config, SchemaCtx, SessionContext, SessionCtx
from ctxpack.contracts.results import SaveResult, StartResult
from ctxpack.contracts.type_aliases import SessionEndTrigger
from ctxpack.extractor import ContextExtractor
from ctxpack.history import HistoryManager
from ctxpack.verifier import SessionVerifier
from ctxpack.watcher import SessionWatcher


class SessionManager:
    def __init__(self) -> None:
        self._config: Config | None = None
        self._schema: SchemaCtx | None = None
        self._repo_path: Path | None = None
        self._watcher: SessionWatcher | None = None
        self._history: HistoryManager = HistoryManager()
        self._verifier: SessionVerifier = SessionVerifier()

    def load(self, repo_path: Path | None = None) -> StartResult:
        repo_path = repo_path or self._find_repo_root(Path.cwd())
        if not repo_path:
            return StartResult(
                ok=False,
                errors=[".ctx/ directory not found. Run 'ctxpack init' first."],
            )
        if not (repo_path / DOT_CTX_DIR).is_dir():
            return StartResult(
                ok=False,
                errors=[
                    f"No .ctx/ directory in {repo_path}. Run 'ctxpack init' first.",
                ],
            )
        self._repo_path = repo_path
        self._config = load_config(repo_path / ".ctx" / "config.yaml")
        try:
            self._schema = self._load_schema(repo_path)
        except FileNotFoundError as e:
            return StartResult(ok=False, errors=[str(e)])
        return StartResult(ok=True, repo_path=repo_path)

    def start(self, repo_path: Path | None = None,
              inject_mode: str | None = None, quiet: bool = False) -> StartResult:
        repo_path = repo_path or self._find_repo_root(Path.cwd())
        if not repo_path:
            return StartResult(
                ok=False,
                errors=[".ctx/ directory not found. Run 'ctxpack init' first."],
            )

        if not (repo_path / DOT_CTX_DIR).is_dir():
            return StartResult(
                ok=False,
                errors=[
                    f"No .ctx/ directory in {repo_path}. Run 'ctxpack init' first.",
                ],
            )

        self._repo_path = repo_path
        self._config = load_config(repo_path / ".ctx" / "config.yaml")
        try:
            self._schema = self._load_schema(repo_path)
        except FileNotFoundError as e:
            return StartResult(ok=False, errors=[str(e)])

        ctx_dir = repo_path / DOT_CTX_DIR

        pending = ctx_dir / PENDING_VERIFY_FILENAME
        if pending.exists():
            self._run_deferred_verify(repo_path)
            pending.unlink(missing_ok=True)

        session = self._load_session(repo_path)

        drift_result = self._detect_drift(repo_path, session)

        session_ctx = SessionContext()
        if session:
            session_ctx = session.context

        compiled = compile_context(self._schema, session_ctx, self._config)

        if quiet:
            injection_mode = "quiet"
        elif inject_mode:
            injection_mode = self._inject_context(
                compiled, repo_path, mode=inject_mode,
            )
        else:
            injection_mode = self._inject_context(compiled, repo_path)

        start_time = datetime.now(UTC).isoformat()
        (ctx_dir / SESSION_START_FILENAME).write_text(start_time)

        return StartResult(
            ok=True,
            repo_path=repo_path,
            injection_mode=injection_mode,
            drift_warnings=drift_result,
            token_count=compiled.total_tokens,
        )

    def start_watch(self, repo_path: Path | None = None) -> StartResult:
        repo_path = repo_path or self._find_repo_root(Path.cwd())
        if not repo_path:
            return StartResult(
                ok=False,
                errors=[".ctx/ directory not found. Run 'ctxpack init' first."],
            )

        if not (repo_path / DOT_CTX_DIR).is_dir():
            return StartResult(
                ok=False,
                errors=[
                    f"No .ctx/ directory in {repo_path}. Run 'ctxpack init' first.",
                ],
            )

        self._repo_path = repo_path
        self._config = load_config(repo_path / ".ctx" / "config.yaml")
        try:
            self._schema = self._load_schema(repo_path)
        except FileNotFoundError as e:
            return StartResult(ok=False, errors=[str(e)])

        ctx_dir = repo_path / DOT_CTX_DIR
        start_time = datetime.now(UTC).isoformat()
        (ctx_dir / SESSION_START_FILENAME).write_text(start_time)

        self._watcher = SessionWatcher(
            idle_minutes=self._config.watcher.idle_minutes,
        )
        self._watcher.start(repo_path, self._on_session_end)

        atexit.register(self._atexit_cleanup)

        return StartResult(
            ok=True,
            repo_path=repo_path,
        )

    def _find_repo_root(self, path: Path) -> Path | None:
        for parent in [path] + list(path.parents):
            if (parent / DOT_CTX_DIR).is_dir():
                return parent
        return None

    def _load_schema(self, repo_path: Path) -> SchemaCtx:
        schema_path = repo_path / DOT_CTX_DIR / SCHEMA_FILENAME
        if schema_path.exists():
            data = yaml.safe_load(schema_path.read_text())
            return SchemaCtx(**data)
        raise FileNotFoundError(f"{schema_path} not found")

    def _load_session(self, repo_path: Path) -> SessionCtx | None:
        session_path = repo_path / DOT_CTX_DIR / SESSION_FILENAME
        if session_path.exists():
            data = yaml.safe_load(session_path.read_text())
            if isinstance(data, dict):
                if isinstance(data.get("saved_at"), str):
                    data["saved_at"] = datetime.fromisoformat(data["saved_at"])
                return SessionCtx(**data)
        return None

    def _detect_drift(self, repo_path: Path,
                      session: SessionCtx | None = None) -> list[Any]:
        if self._schema and self._config:
            result = audit(
                self._schema, session, self._config, repo_path,
            )
            return result.drift_warnings
        return []

    def _inject_context(self, compiled: CompiledContext, repo_path: Path,
                        mode: str | None = None) -> str:
        prompt = emit_system_prompt(compiled)

        claude_code = os.environ.get("CLAUDE_CODE")
        if claude_code:
            inject_path = repo_path / DOT_CTX_DIR / ".injected_context"
            inject_path.write_text(prompt)
            return "claude_code"

        effective_mode = mode or "print"
        if effective_mode == "none":
            return "none"
        elif effective_mode == "file":
            (repo_path / DOT_CTX_DIR / ".injected_context").write_text(prompt)
            return "file"

        sys.stdout.write("\n--- ctxpack context ---\n")
        sys.stdout.write(prompt)
        sys.stdout.write("\n--- end context ---\n")
        sys.stdout.flush()

        return "print"

    def _on_session_end(self, trigger: str) -> None:
        if not self._repo_path or not self._schema or not self._config:
            return

        extractor = ContextExtractor(self._repo_path)
        extracted = extractor.extract(self._schema)

        session_ctx_input = SessionContext(
            task=self._schema.active_context.task,
            active_files=extracted.changed_files,
            known_issues=self._schema.known_issues,
            notes=extracted.notes,
            git_summary=extracted.git_summary,
            shell_cmds=extracted.shell_commands,
        )

        try:
            compiled = compile_context(
                self._schema, session_ctx_input, self._config,
            )
        except ContextTooLargeError as e:
            sys.stderr.write(f"ctxpack warning: {e}\n")
            compiled = compile_context(
                self._schema, session_ctx_input, self._config,
                budget=self._config.token_budget.hard_limit - 1,
            )

        session_ctx = SessionCtx(
            project_id=self._schema.project.name,
            project_name=self._schema.project.name,
            saved_at=datetime.now(UTC),
            session_number=self._get_next_session_number(),
            token_count=compiled.total_tokens,
            context=SessionContext(
                task=self._schema.active_context.task,
                active_files=extracted.changed_files,
                known_issues=self._schema.known_issues,
                notes=extracted.notes,
                git_summary=extracted.git_summary,
                shell_cmds=extracted.shell_commands,
            ),
        )

        dropped = [s.name for s in compiled.sections_dropped]

        verify_result = self._verifier.verify(
            session_ctx,
            previous=self._load_session(self._repo_path),
            config=self._config,
            dropped_sections=dropped,
        )

        if verify_result.confirmed:
            self._history.save(self._repo_path, session_ctx)
            self._save_current_session(self._repo_path, session_ctx)
            self._history.prune(
                self._repo_path,
                keep_days=self._config.session.history_keep_days,
            )

        self._cleanup()

    def _get_next_session_number(self) -> int:
        if not self._repo_path:
            return 1
        entries = self._history.list(self._repo_path)
        if not entries:
            return 1
        nums = []
        for e in entries:
            try:
                data = yaml.safe_load(e.path.read_text())
                nums.append(data.get("session_number", 0))
            except Exception:
                continue
        return max(nums, default=0) + 1

    def _save_current_session(self, repo_path: Path,
                              session: SessionCtx) -> None:
        session_path = repo_path / DOT_CTX_DIR / SESSION_FILENAME
        data = session.model_dump()
        data["saved_at"] = session.saved_at.isoformat()
        session_path.write_text(
            yaml.dump(data, default_flow_style=False, sort_keys=False),
        )

    def _cleanup(self) -> None:
        if not self._repo_path:
            return
        ctx_dir = self._repo_path / DOT_CTX_DIR
        import contextlib
        for name in [
            SESSION_START_FILENAME, SAVING_FILENAME, COMMIT_HOOK_FILENAME,
        ]:
            p = ctx_dir / name
            if p.exists():
                with contextlib.suppress(OSError):
                    p.unlink()

    def _run_deferred_verify(self, repo_path: Path) -> None:
        self._on_session_end("deferred")

    def _atexit_cleanup(self) -> None:
        if self._watcher:
            self._watcher.stop()
        self._cleanup()

    def save(self, trigger: SessionEndTrigger = "explicit") -> SaveResult:
        self._on_session_end(trigger)
        return SaveResult(ok=True, trigger=trigger)
