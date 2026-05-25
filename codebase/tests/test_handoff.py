from __future__ import annotations

from pathlib import Path

from click.testing import CliRunner

from ctxpack.cli import main
from ctxpack.handoff import check_handoff, generate_handoff


class TestHandoff:
    def test_generate_handoff_creates_files(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        repo.mkdir()
        ctx_dir = repo / ".ctx"
        ctx_dir.mkdir()
        (ctx_dir / "config.yaml").write_text(
            "token_budget:\n  reserved: 800\n  warn_at: 700\n  hard_limit: 900\n"
            "session:\n  auto_confirm: false\n  history_keep_days: 30\n"
            "watcher:\n  idle_minutes: 30\n",
        )
        (ctx_dir / "schema.ctx.yaml").write_text(
            "project:\n  name: test-proj\n  domain: gaming\n  lang: [python]\n"
            "active_context:\n  files: [main.py, engine.py]\n"
            "known_issues:\n  - 'collision detection broken'\n"
            "notes:\n  - 'sprint goal: multiplayer'\n",
        )

        result = generate_handoff(repo, agent="codex")
        assert result.ok
        assert result.path is not None
        assert result.path.exists()
        assert result.state_path is not None
        assert result.state_path.exists()
        assert result.context_hash
        assert result.handoff_hash

    def test_generate_handoff_includes_schema_context(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        repo.mkdir()
        ctx_dir = repo / ".ctx"
        ctx_dir.mkdir()
        (ctx_dir / "config.yaml").write_text(
            "token_budget:\n  reserved: 800\n  warn_at: 700\n  hard_limit: 900\n"
            "session:\n  auto_confirm: false\n  history_keep_days: 30\n"
            "watcher:\n  idle_minutes: 30\n",
        )
        (ctx_dir / "schema.ctx.yaml").write_text(
            "project:\n  name: game-project\n  domain: gaming\n  lang: [python, cpp]\n"
            "active_context:\n  files: [main.py, engine.py]\n"
            "known_issues:\n  - 'collision detection broken'\n"
            "notes:\n  - 'sprint goal: multiplayer'\n",
        )

        result = generate_handoff(repo, agent="generic")
        content = result.path.read_text()
        assert "game-project" in content
        assert "gaming" in content
        assert "python" in content
        assert "collision detection broken" in content
        assert "multiplayer" in content
        assert "main.py" in content
        assert "engine.py" in content

    def test_check_handoff_passes_intact(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        repo.mkdir()
        ctx_dir = repo / ".ctx"
        ctx_dir.mkdir()
        (ctx_dir / "config.yaml").write_text(
            "token_budget:\n  reserved: 800\n  warn_at: 700\n  hard_limit: 900\n"
            "session:\n  auto_confirm: false\n  history_keep_days: 30\n"
            "watcher:\n  idle_minutes: 30\n",
        )
        (ctx_dir / "schema.ctx.yaml").write_text(
            "project:\n  name: test\n  domain: test\n  lang: [python]\n",
        )

        generate_handoff(repo)
        check_result = check_handoff(repo)
        assert check_result.ok

    def test_check_handoff_fails_modified(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        repo.mkdir()
        ctx_dir = repo / ".ctx"
        ctx_dir.mkdir()
        (ctx_dir / "config.yaml").write_text(
            "token_budget:\n  reserved: 800\n  warn_at: 700\n  hard_limit: 900\n"
            "session:\n  auto_confirm: false\n  history_keep_days: 30\n"
            "watcher:\n  idle_minutes: 30\n",
        )
        (ctx_dir / "schema.ctx.yaml").write_text(
            "project:\n  name: test\n  domain: test\n  lang: [python]\n",
        )

        generate_handoff(repo)
        handoff_path = repo / ".ctx" / "handoff.md"
        handoff_path.write_text(handoff_path.read_text() + "\n# tampered")
        check_result = check_handoff(repo)
        assert not check_result.ok
        assert "modified" in check_result.errors[0].lower()

    def test_check_handoff_fails_no_files(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        repo.mkdir()
        ctx_dir = repo / ".ctx"
        ctx_dir.mkdir()
        check_result = check_handoff(repo)
        assert not check_result.ok

    def test_handoff_receipt_in_content(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        repo.mkdir()
        ctx_dir = repo / ".ctx"
        ctx_dir.mkdir()
        (ctx_dir / "config.yaml").write_text(
            "token_budget:\n  reserved: 800\n  warn_at: 700\n  hard_limit: 900\n"
            "session:\n  auto_confirm: false\n  history_keep_days: 30\n"
            "watcher:\n  idle_minutes: 30\n",
        )
        (ctx_dir / "schema.ctx.yaml").write_text(
            "project:\n  name: test\n  domain: test\n  lang: [python]\n",
        )

        result = generate_handoff(repo, agent="codex")
        content = result.path.read_text()
        assert "ctxpack receipt:" in content
        assert "project=test" in content

    def test_cli_handoff_command(self, tmp_path: Path) -> None:
        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path):
            runner.invoke(main, ["init"])
            result = runner.invoke(
                main, ["handoff", "--agent", "codex"],
            )
            assert result.exit_code == 0
            assert "Handoff file generated" in result.output
            assert "Receipt:" in result.output

    def test_cli_handoff_check(self, tmp_path: Path) -> None:
        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path):
            runner.invoke(main, ["init"])
            runner.invoke(main, ["handoff"])
            result = runner.invoke(main, ["handoff", "check"])
            assert result.exit_code == 0
            assert "integrity verified" in result.output

    def test_cli_handoff_check_fails_tampered(self, tmp_path: Path) -> None:
        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path) as td:
            runner.invoke(main, ["init"])
            runner.invoke(main, ["handoff"])
            handoff_path = Path(td) / ".ctx" / "handoff.md"
            handoff_path.write_text(handoff_path.read_text() + "\n# tampered")
            result = runner.invoke(main, ["handoff", "check"])
            assert result.exit_code != 0
