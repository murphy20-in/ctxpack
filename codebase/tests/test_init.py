from __future__ import annotations

from pathlib import Path

from ctxpack.init import detect_language_stack, scaffold


class TestDetect:
    def test_init_empty_repo(self, tmp_path: Path) -> None:
        repo = tmp_path / "empty"
        repo.mkdir()
        result = detect_language_stack(repo)
        assert result.language == "unknown"

    def test_init_python_repo(self, tmp_path: Path) -> None:
        repo = tmp_path / "pyproject"
        repo.mkdir()
        (repo / "pyproject.toml").write_text("[project]\nname = 'test'\n")
        result = detect_language_stack(repo)
        assert result.language == "python"

    def test_init_node_repo(self, tmp_path: Path) -> None:
        repo = tmp_path / "node_app"
        repo.mkdir()
        (repo / "package.json").write_text('{"name": "test"}')
        result = detect_language_stack(repo)
        assert result.language == "node"

    def test_init_matlab_repo(self, tmp_path: Path) -> None:
        repo = tmp_path / "matlab_app"
        repo.mkdir()
        (repo / "test.mat").write_text("fake")
        result = detect_language_stack(repo)
        assert result.language == "matlab"

    def test_init_already_initialized(self, tmp_path: Path) -> None:
        repo = tmp_path / "existing"
        repo.mkdir()
        (repo / ".ctx").mkdir()
        result = scaffold(repo)
        assert result.ok
        assert len(result.warnings) > 0

    def test_gitignore_updated(self, tmp_path: Path) -> None:
        repo = tmp_path / "with_gitignore"
        repo.mkdir()
        gitignore = repo / ".gitignore"
        gitignore.write_text("*.pyc\n")
        result = scaffold(repo)
        assert result.ok
        content = gitignore.read_text()
        assert ".ctx/session.yaml" in content
        assert "*.pyc" in content

    def test_git_hook_installed(self, tmp_path: Path) -> None:
        repo = tmp_path / "with_hooks"
        repo.mkdir()
        git_dir = repo / ".git"
        git_dir.mkdir()
        hooks_dir = git_dir / "hooks"
        hooks_dir.mkdir()
        result = scaffold(repo)
        assert result.ok
        hook = hooks_dir / "post-commit"
        assert hook.exists()
        assert hook.stat().st_mode & 0o111
