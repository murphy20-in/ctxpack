from __future__ import annotations

import fnmatch
import re
import subprocess
from datetime import datetime
from pathlib import Path

from ctxpack.contracts.constants import CTXIGNORE_FILENAME
from ctxpack.contracts.models import SchemaCtx
from ctxpack.contracts.results import ExtractResult


class GitHelper:
    def __init__(self, repo_path: Path, timeout: int = 5) -> None:
        self.repo_path = repo_path
        self.timeout = timeout

    def _run(self, args: list[str]) -> str | None:
        try:
            result = subprocess.run(
                ["git"] + args,
                capture_output=True,
                text=True,
                cwd=str(self.repo_path),
                timeout=self.timeout,
            )
            if result.returncode == 0:
                return result.stdout.strip()
            return None
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return None

    def get_changed_files(self, since: datetime | None = None) -> list[str]:
        if since is None:
            return []
        since_str = since.strftime("%Y-%m-%dT%H:%M:%S")
        rev = self._run(["rev-list", "-1", f"--before={since_str}", "HEAD"])
        if not rev:
            return []
        output = self._run(["diff", "--name-only", rev, "HEAD"])
        if output:
            return [f.strip() for f in output.split("\n") if f.strip()]
        return []

    def get_recent_commit_messages(self, n: int = 5) -> list[str]:
        output = self._run(["log", f"-{n}", "--oneline"])
        if output:
            return [ln.strip() for ln in output.split("\n") if ln.strip()]
        return []

    def get_current_branch(self) -> str | None:
        output = self._run(["rev-parse", "--abbrev-ref", "HEAD"])
        return output

    def summarize_diff(self, since: datetime | None = None) -> str:
        if since is None:
            return ""
        since_str = since.strftime("%Y-%m-%dT%H:%M:%S")
        rev = self._run(["rev-list", "-1", f"--before={since_str}", "HEAD"])
        if not rev:
            return ""
        output = self._run(["diff", "--stat", rev, "HEAD"])
        return output or ""


class ContextExtractor:
    def __init__(self, repo_path: Path) -> None:
        self.repo_path = repo_path
        self.git = GitHelper(repo_path)

    def extract(self, schema: SchemaCtx | None = None) -> ExtractResult:
        errors: list[str] = []
        warnings: list[str] = []

        session_start = self._read_session_start()
        all_files: list[str] = []
        annotations: list[dict[str, str]] = []
        git_summary: str | None = None
        current_branch: str | None = None

        if session_start:
            git_files = self.git.get_changed_files(since=session_start)
            all_files.extend(git_files)
            git_summary = self.git.summarize_diff(since=session_start)
            current_branch = self.git.get_current_branch()

        if not all_files:
            for entry in self.repo_path.iterdir():
                if entry.is_file() and not entry.name.startswith("."):
                    all_files.append(entry.name)

        for fname in all_files:
            try:
                fp = self.repo_path / fname
                if fp.exists():
                    parsed = self._parse_annotations(fp)
                    if parsed:
                        annotations.extend(parsed)
            except Exception:
                warnings.append(f"Could not parse annotations in {fname}")

        shell_commands = self._read_shell_history(session_start) if session_start else []
        notes = self._read_notes()
        all_files = self._apply_ctxignore(all_files)
        detected_errors = self._detect_errors(all_files)

        return ExtractResult(
            ok=len(errors) == 0,
            changed_files=all_files,
            annotations=annotations,
            shell_commands=shell_commands,
            notes=notes,
            detected_errors=detected_errors,
            git_summary=git_summary,
            current_branch=current_branch,
            warnings=warnings,
            errors=errors,
        )

    def _read_session_start(self) -> datetime | None:
        path = self.repo_path / ".ctx" / ".session_start"
        if not path.exists():
            return None
        try:
            raw = path.read_text().strip()
            return datetime.fromisoformat(raw)
        except (ValueError, OSError):
            return None

    def _parse_annotations(self, file_path: Path) -> list[dict[str, str]]:
        results: list[dict[str, str]] = []
        try:
            content = file_path.read_text(encoding="utf-8", errors="replace")
            lines = content.split("\n")[:30]
            for line in lines:
                match = re.search(r"@ctx:\s*(.+)", line)
                if match:
                    results.append({
                        "file": str(file_path.name),
                        "annotation": match.group(1).strip(),
                    })
        except OSError:
            pass
        return results

    def _read_shell_history(self, since: datetime | None = None) -> list[str]:
        candidates = [
            Path.home() / ".zsh_history",
            Path.home() / ".bash_history",
            Path.home() / ".local/share/fish/fish_history",
        ]
        commands: list[str] = []
        exclude = {
            "cd", "ls", "cat", "echo", "clear", "pwd", "ll", "la", "which",
            "man", "history", "git", "vim", "nano", "code", "less", "more",
            "aws", "gcloud", "kubectl", "ssh", "scp", "curl", "wget", "export",
            "source", "sudo", "su", "env", "printenv", "set", "unset",
        }
        _secret_patterns = [re.compile(p) for p in [
            r"(?i)(password|passwd|secret|token|key|api_key)\s*[=:]",
            r"(?i)--password\s+\S+",
        ]]
        repo_str = str(self.repo_path)

        for hist_path in candidates:
            if not hist_path.exists():
                continue
            try:
                content = hist_path.read_text(encoding="utf-8", errors="replace")
                for line in content.split("\n"):
                    line = line.strip()
                    if not line:
                        continue
                    cmd = self._extract_command(line)
                    if cmd and cmd.split()[0] not in exclude and repo_str in line and not any(
                        p.search(cmd) for p in _secret_patterns
                    ):
                        commands.append(cmd)
            except OSError:
                continue

        return commands[-8:]

    def _extract_command(self, line: str) -> str | None:
        for prefix in [": ", ":"]:
            if line.startswith(prefix):
                parts = line.split(";", 1)
                if len(parts) > 1:
                    return parts[-1].strip()
        return line.strip() or None

    def _read_notes(self) -> list[str]:
        notes_file = self.repo_path / ".ctx" / ".session_notes"
        if not notes_file.exists():
            return []
        try:
            content = notes_file.read_text(encoding="utf-8", errors="replace")
            return [ln.strip() for ln in content.split("\n") if ln.strip()]
        except OSError:
            return []

    def _detect_errors(self, changed_files: list[str]) -> list[str]:
        errors: list[str] = []
        error_patterns = [r"Error:", r"Exception:", r"FAIL"]
        for f in changed_files:
            fp = self.repo_path / f
            if not fp.exists():
                continue
            try:
                diff = subprocess.run(
                    ["git", "diff", "HEAD", "--", f],
                    capture_output=True,
                    text=True,
                    cwd=str(self.repo_path),
                    timeout=5,
                )
                if diff.returncode == 0:
                    for pattern in error_patterns:
                        for line in diff.stdout.split("\n"):
                            if re.search(pattern, line) and line.startswith("+"):
                                errors.append(f"{f}: {line.strip()}")
            except (subprocess.TimeoutExpired, FileNotFoundError):
                continue
        return errors

    def _apply_ctxignore(self, files: list[str]) -> list[str]:
        ignore_file = self.repo_path / CTXIGNORE_FILENAME
        if not ignore_file.exists():
            ignore_file = self.repo_path / ".ctx" / CTXIGNORE_FILENAME
        if not ignore_file.exists():
            return files
        patterns = [
            ln.strip() for ln in ignore_file.read_text().splitlines()
            if ln.strip() and not ln.startswith("#")
        ]
        result: list[str] = []
        for f in files:
            should_ignore = False
            for p in patterns:
                if fnmatch.fnmatch(f, p):
                    should_ignore = True
                    break
                if p.endswith("/") and (
                    f.startswith(p) or f.startswith(p[:-1] + "/")
                ):
                    should_ignore = True
                    break
                if fnmatch.fnmatch(f, p + "*"):
                    should_ignore = True
                    break
            if not should_ignore:
                result.append(f)
        return result
