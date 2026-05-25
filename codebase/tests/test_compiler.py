from __future__ import annotations

import yaml

from ctxpack.compiler import (
    compile,
    count_tokens,
    emit_mcp_response,
    emit_system_prompt,
    emit_yaml,
)
from ctxpack.contracts.errors import ContextTooLargeError
from ctxpack.contracts.models import (
    Config,
    Constraints,
    ProjectConfig,
    SchemaCtx,
    SessionContext,
    TokenBudgetConfig,
)


def _minimal_schema() -> SchemaCtx:
    return SchemaCtx(
        project=ProjectConfig(name="test", domain="test", lang=["python"]),
    )


def _full_session() -> SessionContext:
    return SessionContext(
        task="implement feature X",
        active_files=["src/main.py", "tests/test_main.py"],
        known_issues=["bug in parser"],
        notes=["refactored module"],
        git_summary="3 files changed, +45 -12",
        shell_cmds=["pytest tests/", "ruff check .", "python src/main.py"],
    )


class TestTokenCounting:
    def test_token_counting(self) -> None:
        text = "Hello, world! This is a test."
        count = count_tokens(text)
        assert count > 0


class TestCompile:
    def test_compile_within_budget(self) -> None:
        schema = _minimal_schema()
        session = _full_session()
        cfg = Config()
        result = compile(schema, session, cfg)
        assert result.total_tokens <= cfg.token_budget.reserved

    def test_compile_drops_lowest_priority(self) -> None:
        schema = _minimal_schema()
        session = SessionContext(
            task="test",
            active_files=[f"file{i}.py" for i in range(100)],
            shell_cmds=["cmd1", "cmd2", "cmd3"],
        )
        cfg = Config(token_budget=TokenBudgetConfig(reserved=50, warn_at=40, hard_limit=900))
        result = compile(schema, session, cfg)
        dropped_names = [s.name for s in result.sections_dropped]
        assert "shell_cmds" in dropped_names or len(result.sections_dropped) > 0

    def test_compile_never_drops_identity(self) -> None:
        schema = _minimal_schema()
        session = SessionContext()
        cfg = Config(token_budget=TokenBudgetConfig(reserved=10, warn_at=5, hard_limit=900))
        try:
            result = compile(schema, session, cfg)
            kept_names = [s.name for s in result.sections_kept]
            assert "identity" in kept_names
        except ContextTooLargeError:
            pass

    def test_compile_never_drops_constraints(self) -> None:
        schema = SchemaCtx(
            project=ProjectConfig(name="test", domain="test", lang=["python"]),
            constraints=Constraints(never=["use print"], always=["type hints"]),
        )
        session = SessionContext()
        cfg = Config(token_budget=TokenBudgetConfig(reserved=10, warn_at=5, hard_limit=900))
        try:
            result = compile(schema, session, cfg)
            kept_names = [s.name for s in result.sections_kept]
            assert "constraints" in kept_names
        except ContextTooLargeError:
            pass

    def test_compile_never_drops_task(self) -> None:
        schema = _minimal_schema()
        session = SessionContext(task="critical task")
        cfg = Config(token_budget=TokenBudgetConfig(reserved=10, warn_at=5, hard_limit=900))
        try:
            result = compile(schema, session, cfg)
            kept_names = [s.name for s in result.sections_kept]
            assert "task" in kept_names
        except ContextTooLargeError:
            pass

    def test_compile_sections_ordered(self) -> None:
        schema = _minimal_schema()
        session = _full_session()
        cfg = Config()
        result = compile(schema, session, cfg)
        priorities = [s.priority for s in result.sections_kept]
        assert priorities == sorted(priorities)


class TestEmit:
    def test_emit_yaml(self) -> None:
        schema = _minimal_schema()
        session = _full_session()
        cfg = Config()
        result = compile(schema, session, cfg)
        yaml_str = emit_yaml(result)
        parsed = yaml.safe_load(yaml_str)
        assert "ctxpack_context" in parsed
        assert "_token_info" in parsed

    def test_emit_system_prompt(self) -> None:
        schema = _minimal_schema()
        session = _full_session()
        cfg = Config()
        result = compile(schema, session, cfg)
        prompt = emit_system_prompt(result)
        assert prompt.startswith("# Project context [ctxpack]")
        assert str(result.total_tokens) in prompt

    def test_emit_mcp_response(self) -> None:
        schema = _minimal_schema()
        session = _full_session()
        cfg = Config()
        result = compile(schema, session, cfg)
        resp = emit_mcp_response(result)
        assert "context" in resp
        assert "token_count" in resp
        assert resp["token_count"] == result.total_tokens
