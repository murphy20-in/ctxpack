from __future__ import annotations

import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

import yaml

from ctxpack.contracts.constants import HISTORY_DIR, HISTORY_FILENAME_FORMAT, PINNED_SUFFIX
from ctxpack.contracts.models import SessionCtx
from ctxpack.contracts.results import DeterministicResult


class HistoryEntry:
    def __init__(self, path: Path, date: datetime, pinned: bool = False) -> None:
        self.path = path
        self.date = date
        self.pinned = pinned


class HistoryManager:
    def save(self, repo_path: Path, session: SessionCtx) -> Path:
        history_dir = repo_path / ".ctx" / HISTORY_DIR
        history_dir.mkdir(parents=True, exist_ok=True)

        filename = session.saved_at.strftime(HISTORY_FILENAME_FORMAT) + ".yaml"
        dest = history_dir / filename

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                suffix=".yaml.tmp",
                dir=str(history_dir),
                delete=False,
            ) as tmp:
                tmp_path = Path(tmp.name)
                yaml.dump(
                    session.model_dump(), tmp,
                    default_flow_style=False, sort_keys=False,
                )
                tmp.flush()
                os.fsync(tmp.fileno())
            shutil.move(str(tmp_path), str(dest))
        except Exception:
            if tmp_path.exists():
                tmp_path.unlink()
            raise

        return dest

    def list(self, repo_path: Path) -> list[HistoryEntry]:
        history_dir = repo_path / ".ctx" / HISTORY_DIR
        if not history_dir.exists():
            return []

        entries: list[HistoryEntry] = []
        for p in sorted(history_dir.iterdir()):
            pinned = p.name.endswith(PINNED_SUFFIX)
            if pinned:
                base = p.name[:-len(PINNED_SUFFIX)]
                stem = Path(base).stem
            elif p.suffix == ".yaml":
                stem = p.stem
            else:
                continue
            try:
                date = datetime.strptime(stem, HISTORY_FILENAME_FORMAT)
                entries.append(HistoryEntry(path=p, date=date, pinned=pinned))
            except ValueError:
                continue
        return entries

    def restore(self, repo_path: Path, date_str: str) -> SessionCtx:
        history_dir = repo_path / ".ctx" / HISTORY_DIR
        target = history_dir / f"{date_str}.yaml"
        pinned_target = history_dir / f"{date_str}.yaml{PINNED_SUFFIX}"
        if not target.exists() and not pinned_target.exists():
            for p in sorted(history_dir.glob(f"{date_str}*.yaml*")):
                target = p
                break
            else:
                raise FileNotFoundError(f"No snapshot matching {date_str}")
        elif pinned_target.exists():
            target = pinned_target

        data = yaml.safe_load(target.read_text())
        return SessionCtx(**data)

    def prune(self, repo_path: Path, keep_days: int = 30) -> DeterministicResult:
        history_dir = repo_path / ".ctx" / HISTORY_DIR
        if not history_dir.exists():
            return DeterministicResult(ok=True)

        cutoff = datetime.now().timestamp() - (keep_days * 86400)
        removed = 0
        errors: list[str] = []

        entries = self.list(repo_path)
        entries.sort(key=lambda e: e.date)

        unpinned = [e for e in entries if not e.pinned]

        for entry in unpinned:
            if entry.date.timestamp() < cutoff and entry.path.exists():
                try:
                    entry.path.unlink()
                    removed += 1
                except OSError as e:
                    errors.append(f"Could not remove {entry.path}: {e}")

        return DeterministicResult(ok=len(errors) == 0, errors=errors)

    def pin(self, repo_path: Path, date_str: str) -> Path:
        history_dir = repo_path / ".ctx" / HISTORY_DIR
        source = history_dir / f"{date_str}.yaml"
        if not source.exists():
            raise FileNotFoundError(f"No snapshot matching {date_str}")
        dest = source.with_name(source.name + PINNED_SUFFIX)
        shutil.move(str(source), str(dest))
        return dest
