from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import yaml

from ctxpack.contracts.results import DetectResult, ScaffoldResult

_LANG_DETECTORS: dict[str, list[str]] = {
    "python": ["pyproject.toml", "requirements.txt", "setup.py", "setup.cfg"],
    "node": ["package.json"],
    "go": ["go.mod"],
    "rust": ["Cargo.toml"],
    "matlab": ["*.mat"],
    "c_cpp": ["Makefile", "CMakeLists.txt"],
}


def detect_language_stack(repo_path: Path) -> DetectResult:
    detected: dict[str, list[str]] = {}
    warnings: list[str] = []

    for lang, patterns in _LANG_DETECTORS.items():
        found: list[str] = []
        for pattern in patterns:
            if "*" in pattern:
                matches = list(repo_path.glob(pattern))
                found.extend(str(m.relative_to(repo_path)) for m in matches)
            elif (repo_path / pattern).exists():
                found.append(pattern)
        if found:
            detected[lang] = found

    language = "unknown"
    if "python" in detected:
        language = "python"
    elif "node" in detected:
        language = "node"
    elif "go" in detected:
        language = "go"
    elif "rust" in detected:
        language = "rust"
    elif "matlab" in detected:
        language = "matlab"
    elif "c_cpp" in detected:
        language = "c_cpp"
    elif detected:
        language = list(detected.keys())[0]

    return DetectResult(ok=True, language=language, stack_files=detected, warnings=warnings)


def scaffold(repo_path: Path, force: bool = False) -> ScaffoldResult:
    created: list[Path] = []
    errors: list[str] = []
    warnings: list[str] = []

    ctx_dir = repo_path / ".ctx"
    if ctx_dir.exists() and not force:
        warnings.append(".ctx/ already exists (use --force to overwrite)")
        return ScaffoldResult(ok=True, created=[], language="unknown", warnings=warnings)

    try:
        ctx_dir.mkdir(exist_ok=True)
        created.append(ctx_dir)

        detect_result = detect_language_stack(repo_path)
        lang = detect_result.language

        schema_path = ctx_dir / "schema.ctx.yaml"
        if not schema_path.exists() or force:
            schema_data = {
                "project": {
                    "name": repo_path.name,
                    "domain": "unknown",
                    "lang": [lang] if lang != "unknown" else ["unknown"],
                },
                "constraints": {
                    "never": [],
                    "always": [],
                },
                "active_context": {
                    "task": "",
                },
            }
            schema_path.write_text(
                yaml.dump(schema_data, default_flow_style=False, sort_keys=False)
            )
            created.append(schema_path)

        session_path = ctx_dir / "session.yaml"
        if not session_path.exists() or force:
            session_data = {
                "project_id": "",
                "project_name": "",
                "saved_at": datetime.now(UTC).isoformat(),
                "session_number": 0,
                "token_count": 0,
                "context": {
                    "task": "",
                    "active_files": [],
                    "known_issues": [],
                    "notes": [],
                    "git_summary": "",
                    "shell_cmds": [],
                },
            }
            session_path.write_text(
                yaml.dump(session_data, default_flow_style=False, sort_keys=False)
            )
            created.append(session_path)

        history_dir = ctx_dir / "history"
        history_dir.mkdir(exist_ok=True)
        created.append(history_dir)

        config_path = ctx_dir / "config.yaml"
        if not config_path.exists() or force:
            config_data = {
                "token_budget": {
                    "reserved": 800,
                    "warn_at": 700,
                    "hard_limit": 900,
                    "model": "claude-sonnet-4-6",
                },
                "session": {
                    "auto_confirm": False,
                    "verify_timeout_seconds": 300,
                    "history_keep_days": 30,
                },
                "watcher": {"idle_minutes": 30},
            }
            config_path.write_text(
                yaml.dump(config_data, default_flow_style=False, sort_keys=False)
            )
            created.append(config_path)

        ctxignore_path = repo_path / ".ctxignore"
        if not ctxignore_path.exists() or force:
            ctxignore_path.write_text(
                "# ctxpack ignore patterns\n"
                "*.pyc\n"
                "__pycache__/\n"
                ".venv/\n"
                "node_modules/\n"
            )
            created.append(ctxignore_path)

        gitignore_path = repo_path / ".gitignore"
        gitignore_entries = (
            "\n# ctxpack\n"
            ".ctx/session.yaml\n"
            ".ctx/.session_notes\n"
            ".ctx/.session_start\n"
            ".ctx/.saving\n"
            ".ctx/.commit_hook\n"
            ".ctx/.pending_verify\n"
            ".ctx/.injected_context\n"
            ".ctx/handoff.md\n"
            ".ctx/.last_handoff.yaml\n"
        )
        if gitignore_path.exists():
            content = gitignore_path.read_text()
            if ".ctx/session.yaml" not in content:
                with gitignore_path.open("a") as f:
                    f.write(gitignore_entries)
        else:
            gitignore_path.write_text(
                "# ctxpack\n"
                ".ctx/session.yaml\n"
                ".ctx/.session_notes\n"
                ".ctx/.session_start\n"
                ".ctx/.saving\n"
                ".ctx/.commit_hook\n"
                ".ctx/.pending_verify\n"
                ".ctx/.injected_context\n"
                ".ctx/handoff.md\n"
                ".ctx/.last_handoff.yaml\n"
            )
            created.append(gitignore_path)

        hook_dir = repo_path / ".git" / "hooks"
        if hook_dir.exists():
            hook_path = hook_dir / "post-commit"
            hook_content = (
                "#!/bin/sh\n"
                "# ctxpack post-commit hook\n"
                'touch "$(git rev-parse --show-toplevel)/.ctx/.commit_hook"\n'
            )
            if not hook_path.exists() or force:
                hook_path.write_text(hook_content)
                hook_path.chmod(0o755)
                created.append(hook_path)

    except PermissionError as e:
        errors.append(f"permission denied: {e}")
        return ScaffoldResult(ok=False, errors=errors, language="unknown")

    return ScaffoldResult(ok=True, created=created, language=lang, warnings=warnings)
