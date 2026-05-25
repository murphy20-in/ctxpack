from __future__ import annotations

from pathlib import Path

from ctxpack.watcher import SessionWatcher


class TestWatcher:
    def test_watcher_stop(self) -> None:
        watcher = SessionWatcher(idle_minutes=60)
        watcher.stop()
        assert watcher._stop_event.is_set()

    def test_watcher_commit_trigger(self, tmp_path: Path) -> None:
        watcher = SessionWatcher(idle_minutes=60)
        repo = tmp_path / "repo"
        repo.mkdir()
        ctx_dir = repo / ".ctx"
        ctx_dir.mkdir()

        triggers: list[str] = []

        def on_end(trigger: str) -> None:
            triggers.append(trigger)

        watcher._repo_path = repo
        watcher._on_end = on_end

        assert not watcher._check_commit_hook()
        (ctx_dir / ".commit_hook").touch()
        assert watcher._check_commit_hook()

    def test_watcher_explicit_trigger(self, tmp_path: Path) -> None:
        watcher = SessionWatcher(idle_minutes=60)
        repo = tmp_path / "repo2"
        repo.mkdir()
        ctx_dir = repo / ".ctx"
        ctx_dir.mkdir()

        watcher._repo_path = repo
        assert not watcher._check_explicit_save()
        (ctx_dir / ".saving").touch()
        assert watcher._check_explicit_save()
