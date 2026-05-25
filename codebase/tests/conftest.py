from __future__ import annotations

from pathlib import Path

import pytest

from ctxpack.contracts.models import (
    ActiveContext,
    Constraints,
    Conventions,
    ProjectConfig,
    SchemaCtx,
    SessionContext,
    SessionCtx,
)
from ctxpack.contracts.results import DriftWarning


@pytest.fixture
def tmp_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "test_repo"
    repo.mkdir()
    ctx_dir = repo / ".ctx"
    ctx_dir.mkdir()
    (ctx_dir / "schema.ctx.yaml").write_text(
        "project:\n  name: test\n  domain: testing\n  lang: [python]\n"
    )
    return repo


@pytest.fixture
def valid_schema() -> SchemaCtx:
    return SchemaCtx(
        project=ProjectConfig(
            name="test-project",
            domain="testing",
            lang=["python"],
            entry_point="main.py",
            description="A test project",
        ),
        conventions=Conventions(
            naming="snake_case",
            units="metric",
            patterns=["test_*.py"],
        ),
        constraints=Constraints(
            never=["use print"],
            always=["type hints"],
        ),
        active_context=ActiveContext(
            task="testing the schema",
            files=["main.py", "utils.py"],
            branch="main",
        ),
        known_issues=["issue-1", "issue-2"],
        notes=["note-1", "note-2"],
    )


@pytest.fixture
def full_schema() -> SchemaCtx:
    return SchemaCtx(
        project=ProjectConfig(
            name="test-project",
            domain="testing",
            lang=["python", "rust"],
            entry_point="src/lib.rs",
            description="Full test project",
        ),
        conventions=Conventions(
            naming="PascalCase",
            units="imperial",
            patterns=["*.rs", "*.py"],
        ),
        constraints=Constraints(
            never=["unsafe", "unwrap"],
            always=["document public API", "test every function"],
        ),
        active_context=ActiveContext(
            task="building everything",
            files=["src/lib.rs", "src/main.py", "tests/test_all.py"],
            branch="feature/test",
        ),
        known_issues=["performance in hot path", "memory leak in parser"],
        notes=["use rayon for parallelism", "consider mpsc channels"],
    )


@pytest.fixture
def valid_session() -> SessionCtx:
    import datetime

    return SessionCtx(
        project_id="abc123",
        project_name="test-project",
        saved_at=datetime.datetime(2025, 5, 19, 14, 30, 0),
        session_number=1,
        token_count=450,
        context=SessionContext(
            task="writing tests",
            active_files=["main.py"],
            known_issues=["bug in parser"],
            notes=["refactored parser module"],
            git_summary="2 files changed, +45 -12",
            shell_cmds=["pytest tests/", "ruff check ."],
        ),
    )


@pytest.fixture
def drift_warning() -> DriftWarning:
    return DriftWarning(type="stale_file", message="File not found", file=Path("missing.py"))
