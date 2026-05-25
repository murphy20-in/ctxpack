from __future__ import annotations

import signal
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

_HAS_WATCHDOG = False
try:
    from watchdog.events import FileSystemEventHandler  # noqa: F811
    from watchdog.observers import Observer  # noqa: F811
    _HAS_WATCHDOG = True
except ImportError:
    pass


class SessionWatcher:
    def __init__(self, idle_minutes: int = 30) -> None:
        self.idle_minutes = idle_minutes
        self._observer: Any = None
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._on_end: Callable[[str], None] | None = None
        self._save_in_progress = False
        self._repo_path: Path | None = None
        self._observer_ready = threading.Event()
        self._last_activity: float = 0.0

    def start(self, repo_path: Path, on_end: Callable[[str], None]) -> None:
        self._repo_path = repo_path
        self._on_end = on_end

        self._stop_event.clear()

        self._thread = threading.Thread(
            target=self._run, daemon=True, name="ctxpack-watcher",
        )
        self._thread.start()

        self._observer_ready.wait(timeout=5)

    def stop(self) -> None:
        self._stop_event.set()
        import contextlib
        if self._observer:
            with contextlib.suppress(Exception):
                self._observer.stop()
            if self._observer_ready.is_set():
                with contextlib.suppress(RuntimeError):
                    self._observer.join(timeout=2)

    def _run(self) -> None:
        if self._repo_path is None:
            return

        self._start_file_watcher(self._repo_path)
        self._start_signal_handler()

        self._last_activity = time.time()
        check_interval = 10

        while not self._stop_event.is_set():
            trigger: str | None = None

            if self._check_commit_hook():
                trigger = "commit"
            elif self._check_explicit_save():
                trigger = "explicit"
            elif self._check_idle_timeout(self._last_activity):
                trigger = "idle"

            if trigger and not self._save_in_progress:
                self._save_in_progress = True
                if self._on_end:
                    self._on_end(trigger)
                self._save_in_progress = False
                self._cleanup_triggers()

            time.sleep(check_interval)

    def _start_file_watcher(self, repo_path: Path) -> None:
        if not _HAS_WATCHDOG:
            self._observer_ready.set()
            return

        class ChangeHandler(FileSystemEventHandler):
            def __init__(self, watcher: SessionWatcher) -> None:
                self.watcher = watcher

            def on_any_event(self, event: object) -> None:
                self.watcher._notify_activity()

        self._observer = Observer()
        try:
            self._observer.schedule(
                ChangeHandler(self), str(repo_path), recursive=True,
            )
        except Exception:
            self._observer_ready.set()
            return
        self._observer.daemon = True
        self._observer.start()
        self._observer_ready.set()

    def _start_signal_handler(self) -> None:
        import contextlib

        def handler(signum: int, frame: object) -> None:
            self._stop_event.set()

        with contextlib.suppress(AttributeError, ValueError):
            signal.signal(signal.SIGHUP, handler)

    def _notify_activity(self) -> None:
        self._last_activity = time.time()

    def _check_commit_hook(self) -> bool:
        if self._repo_path is None:
            return False
        hook_file = self._repo_path / ".ctx" / ".commit_hook"
        return hook_file.exists()

    def _check_explicit_save(self) -> bool:
        if self._repo_path is None:
            return False
        save_file = self._repo_path / ".ctx" / ".saving"
        return save_file.exists()

    def _check_idle_timeout(self, last_activity: float) -> bool:
        elapsed = time.time() - last_activity
        return elapsed >= self.idle_minutes * 60

    def _cleanup_triggers(self) -> None:
        if self._repo_path is None:
            return
        for name in [".commit_hook", ".saving"]:
            p = self._repo_path / ".ctx" / name
            try:
                if p.exists():
                    p.unlink()
            except OSError:
                pass
