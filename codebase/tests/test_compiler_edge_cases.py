from __future__ import annotations

import pytest

from ctxpack.compiler import compile, count_tokens, make_sections
from ctxpack.contracts.errors import ContextTooLargeError
from ctxpack.contracts.models import (
    ActiveContext,
    Config,
    Constraints,
    ProjectConfig,
    SchemaCtx,
    SessionContext,
    TokenBudgetConfig,
)


class TestEdgeCases:
    def test_empty_schema(self) -> None:
        schema = SchemaCtx(
            project=ProjectConfig(name="test", domain="test", lang=["python"]),
        )
        session = SessionContext()
        cfg = Config()
        result = compile(schema, session, cfg)
        assert result.total_tokens > 0
        kept_names = [s.name for s in result.sections_kept]
        assert "identity" in kept_names

    def test_unicode_in_constraints(self) -> None:
        schema = SchemaCtx(
            project=ProjectConfig(name="test", domain="test", lang=["python"]),
            constraints=Constraints(
                never=["😀emoji", "日本語characters"],
                always=["🚀rocket"],
            ),
        )
        session = SessionContext()
        sections = make_sections(schema, session)

        constraints_sections = [s for s in sections if s.name == "constraints"]
        assert len(constraints_sections) > 0
        assert constraints_sections[0].tokens > 0

    def test_very_long_task_truncated(self) -> None:
        very_long_task = "word " * 500
        schema = SchemaCtx(
            project=ProjectConfig(name="test", domain="test", lang=["python"]),
            active_context=ActiveContext(task=very_long_task),
        )
        session = SessionContext()
        sections = make_sections(schema, session)
        task_sections = [s for s in sections if s.name == "task"]
        assert len(task_sections) > 0
        assert "..." in task_sections[0].content or len(task_sections[0].content) < 2000

    def test_all_sections_fit_799(self) -> None:
        schema = SchemaCtx(
            project=ProjectConfig(name="test", domain="test", lang=["python"]),
            constraints=Constraints(
                never=["use print"],
                always=["type hints"],
            ),
            active_context=ActiveContext(task="small task", files=["a.py"]),
        )
        session = SessionContext(
            task="small task",
            active_files=["a.py", "b.py"],
            known_issues=["issue1"],
            notes=["note1"],
            git_summary="1 file changed",
            shell_cmds=["cmd1"],
        )
        cfg = Config(token_budget=TokenBudgetConfig(reserved=799, warn_at=700, hard_limit=900))
        result = compile(schema, session, cfg)
        assert result.total_tokens <= 799

    def test_hard_limit_exceeded(self) -> None:
        huge_task = "critical " * 500
        schema = SchemaCtx(
            project=ProjectConfig(name="test", domain="test", lang=["python"]),
            constraints=Constraints(
                never=["x"] * 100,
                always=["y"] * 100,
            ),
            active_context=ActiveContext(task=huge_task),
        )
        session = SessionContext()
        cfg = Config(token_budget=TokenBudgetConfig(reserved=10, warn_at=5, hard_limit=20))
        with pytest.raises(ContextTooLargeError):
            compile(schema, session, cfg)


def test_token_count_known_string() -> None:
    text = "Hello, world!"
    count = count_tokens(text)
    assert count == 4
