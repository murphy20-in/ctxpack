from __future__ import annotations

from datetime import UTC, datetime

from rich.console import Console

from ctxpack.contracts.models import (
    Config,
    SessionConfig,
    SessionContext,
    SessionCtx,
    TokenBudgetConfig,
)
from ctxpack.verifier import SessionVerifier


def _make_session(token_count: int = 100) -> SessionCtx:
    return SessionCtx(
        project_id="test",
        project_name="test",
        saved_at=datetime(2025, 5, 19, 14, 30, 0, tzinfo=UTC),
        session_number=1,
        token_count=token_count,
        context=SessionContext(
            task="test task",
            active_files=["main.py"],
            known_issues=["bug"],
            notes=["note1"],
            git_summary="1 file changed",
            shell_cmds=["pytest"],
        ),
    )


class TestVerifier:
    def test_verify_non_tty_auto_confirm(self) -> None:
        verifier = SessionVerifier(console=Console())
        session = _make_session()
        cfg = Config(
            token_budget=TokenBudgetConfig(reserved=800, warn_at=700, hard_limit=900),
            session=SessionConfig(auto_confirm=False),
        )
        result = verifier.verify(session, config=cfg)
        assert result.confirmed

    def test_verify_auto_confirm_true(self) -> None:
        verifier = SessionVerifier(console=Console())
        session = _make_session()
        cfg = Config(
            token_budget=TokenBudgetConfig(reserved=800, warn_at=700, hard_limit=900),
            session=SessionConfig(auto_confirm=True),
        )
        result = verifier.verify(session, config=cfg)
        assert result.confirmed

    def test_verify_diff_shown(self) -> None:
        verifier = SessionVerifier(console=Console())
        session = _make_session()
        prev = _make_session()
        result = verifier.verify(
            session,
            previous=prev,
            config=Config(),
        )
        assert result.confirmed
