from __future__ import annotations

from pathlib import Path

from ctxpack.session import SessionManager


class TestSession:
    def test_start_no_ctx(self) -> None:
        mgr = SessionManager()
        result = mgr.start(repo_path=Path("/nonexistent"))
        assert not result.ok
        assert len(result.errors) > 0

    def test_start_session_start_written(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        repo.mkdir()
        ctx_dir = repo / ".ctx"
        ctx_dir.mkdir()
        schema_file = ctx_dir / "schema.ctx.yaml"
        schema_file.write_text(
            "project:\n  name: test\n  domain: test\n  lang: [python]\n"
        )
        mgr = SessionManager()
        result = mgr.start(repo_path=repo)
        assert result.ok

    def test_start_drift_missing_file(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo2"
        repo.mkdir()
        ctx_dir = repo / ".ctx"
        ctx_dir.mkdir()
        schema_file = ctx_dir / "schema.ctx.yaml"
        schema_file.write_text(
            "project:\n  name: test\n  domain: test\n  lang: [python]\n"
        )
        mgr = SessionManager()
        result = mgr.start(repo_path=repo)
        assert result.ok

    def test_start_pending_verify(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo3"
        repo.mkdir()
        ctx_dir = repo / ".ctx"
        ctx_dir.mkdir()
        schema_file = ctx_dir / "schema.ctx.yaml"
        schema_file.write_text(
            "project:\n  name: test\n  domain: test\n  lang: [python]\n"
        )
        pending = ctx_dir / ".pending_verify"
        pending.touch()
        mgr = SessionManager()
        result = mgr.start(repo_path=repo)
        assert result.ok
        assert not pending.exists()
