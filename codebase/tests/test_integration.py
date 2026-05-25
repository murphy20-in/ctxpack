from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from ctxpack.compiler import compile as compile_context
from ctxpack.compiler import emit_yaml
from ctxpack.contracts.errors import ContextTooLargeError
from ctxpack.contracts.models import (
    ActiveContext,
    Config,
    Constraints,
    ProjectConfig,
    SchemaCtx,
    SessionConfig,
    SessionContext,
    SessionCtx,
    TokenBudgetConfig,
    WatcherConfig,
)
from ctxpack.history import HistoryManager
from ctxpack.init import scaffold


class TestIntegration:
    def test_full_init_to_save(self, tmp_path: Path) -> None:
        repo = tmp_path / "full_test"
        repo.mkdir()

        result = scaffold(repo)
        assert result.ok
        assert (repo / ".ctx" / "schema.ctx.yaml").exists()

        schema = SchemaCtx(
            project=ProjectConfig(name="full_test", domain="testing", lang=["python"]),
            active_context=ActiveContext(task="integration test"),
        )
        schema_path = repo / ".ctx" / "schema.ctx.yaml"
        schema_path.write_text(
            yaml.dump(schema.model_dump(), default_flow_style=False, sort_keys=False)
        )

        session = SessionContext(
            task="integration test",
            active_files=["main.py"],
            known_issues=["bug"],
            notes=["refactored"],
            git_summary="1 file changed",
            shell_cmds=["pytest"],
        )
        cfg = Config(
            token_budget=TokenBudgetConfig(reserved=800, warn_at=700, hard_limit=900),
            session=SessionConfig(auto_confirm=True),
            watcher=WatcherConfig(idle_minutes=60),
        )

        compiled = compile_context(schema, session, cfg)
        assert compiled.total_tokens <= 800
        assert len(compiled.sections_kept) > 0

        ctx = yaml.safe_load(emit_yaml(compiled))
        assert "ctxpack_context" in ctx
        assert "_token_info" in ctx
        assert ctx["_token_info"]["total_tokens"] <= 800

        history = HistoryManager()
        saved = SessionCtx(
            project_id="full_test",
            project_name="full_test",
            saved_at=__import__("datetime").datetime(2025, 5, 19, 14, 30, 0),
            session_number=1,
            token_count=compiled.total_tokens,
            context=session,
        )
        path = history.save(repo, saved)
        assert path.exists()

        restored = history.restore(repo, path.stem)
        assert restored.project_name == "full_test"

    def test_token_budget_enforced(self) -> None:
        schema = SchemaCtx(
            project=ProjectConfig(name="test", domain="test", lang=["python"]),
            constraints=Constraints(
                never=["x"] * 200,
                always=["y"] * 200,
            ),
            active_context=ActiveContext(task="x" * 10000),
        )
        session = SessionContext()
        cfg = Config(token_budget=TokenBudgetConfig(reserved=10, warn_at=5, hard_limit=20))
        with pytest.raises(ContextTooLargeError):
            compile_context(schema, session, cfg)

    def test_note_command(self, tmp_path: Path) -> None:
        repo = tmp_path / "notes_test"
        repo.mkdir()
        ctx_dir = repo / ".ctx"
        ctx_dir.mkdir()

        notes_file = ctx_dir / ".session_notes"
        notes_file.write_text("")

        from ctxpack.extractor import ContextExtractor
        extractor = ContextExtractor(repo)
        result = extractor.extract()
        assert len(result.notes) == 0

        with notes_file.open("a") as f:
            f.write("test note 1\n")
            f.write("test note 2\n")

        result = extractor.extract()
        assert "test note 1" in result.notes
        assert "test note 2" in result.notes
