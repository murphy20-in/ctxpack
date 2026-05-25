from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from ctxpack.contracts.models import SessionContext, SessionCtx
from ctxpack.history import HistoryManager


def _make_session(suffix: str = "") -> SessionCtx:
    return SessionCtx(
        project_id="test",
        project_name=f"test{suffix}",
        saved_at=datetime(2025, 5, 19, 14, 30, 0, tzinfo=UTC),
        session_number=1,
        token_count=100,
        context=SessionContext(task=f"test task{suffix}"),
    )


class TestHistory:
    def test_save_archives_previous(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        repo.mkdir()
        ctx_dir = repo / ".ctx"
        ctx_dir.mkdir()
        hm = HistoryManager()
        session = _make_session()
        path = hm.save(repo, session)
        assert path.exists()
        assert path.suffix == ".yaml"

    def test_restore_fuzzy_match(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo2"
        repo.mkdir()
        ctx_dir = repo / ".ctx"
        ctx_dir.mkdir()
        history_dir = ctx_dir / "history"
        history_dir.mkdir()
        session_file = history_dir / "2025-05-19_1430.yaml"
        import yaml
        session = _make_session()
        session_file.write_text(
            yaml.dump(session.model_dump(), default_flow_style=False, sort_keys=False)
        )

        hm = HistoryManager()
        restored = hm.restore(repo, "2025-05-19")
        assert restored.project_name == "test"

    def test_pin_rename(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo3"
        repo.mkdir()
        ctx_dir = repo / ".ctx"
        ctx_dir.mkdir()
        history_dir = ctx_dir / "history"
        history_dir.mkdir()
        session_file = history_dir / "2025-05-19_1430.yaml"
        import yaml
        session = _make_session()
        session_file.write_text(
            yaml.dump(session.model_dump(), default_flow_style=False, sort_keys=False)
        )

        hm = HistoryManager()
        pinned = hm.pin(repo, "2025-05-19_1430")
        assert pinned.name.endswith(".PINNED")
        assert not session_file.exists()

    def test_prune_keeps_pinned(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo4"
        repo.mkdir()
        ctx_dir = repo / ".ctx"
        ctx_dir.mkdir()
        history_dir = ctx_dir / "history"
        history_dir.mkdir()
        import yaml
        session = _make_session()

        old_file = history_dir / "2020-01-01_0000.yaml"
        old_file.write_text(
            yaml.dump(session.model_dump(), default_flow_style=False, sort_keys=False)
        )

        pinned_file = history_dir / "2020-01-02_0000.yaml.PINNED"
        pinned_file.write_text(
            yaml.dump(session.model_dump(), default_flow_style=False, sort_keys=False)
        )

        hm = HistoryManager()
        result = hm.prune(repo, keep_days=30)
        assert result.ok
        assert pinned_file.exists()
