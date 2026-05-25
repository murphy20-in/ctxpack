from __future__ import annotations

from pathlib import Path

from click.testing import CliRunner

from ctxpack.cli import main


def test_cli_version() -> None:
    runner = CliRunner()
    result = runner.invoke(main, ["--version"])
    assert result.exit_code == 0
    assert "ctxpack, version 0.1.0" in result.output


def test_cli_help() -> None:
    runner = CliRunner()
    result = runner.invoke(main, ["--help"])
    assert result.exit_code == 0
    assert "init" in result.output
    assert "save" in result.output
    assert "history" in result.output


def test_cli_no_ctx_dir(tmp_path: Path) -> None:
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        result = runner.invoke(main)
        assert result.exit_code == 0
        assert "Run 'ctxpack init' first" in result.output


def test_cli_init_and_status(tmp_path: Path) -> None:
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path) as td:
        result = runner.invoke(main, ["init"])
        assert result.exit_code == 0
        assert "ctxpack initialized" in result.output
        ctx_dir = Path(td) / ".ctx"
        assert ctx_dir.is_dir()
        assert (ctx_dir / "schema.ctx.yaml").exists()

        result = runner.invoke(main, ["status"])
        assert result.exit_code == 0
        assert "Project:" in result.output


def test_cli_compile(tmp_path: Path) -> None:
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        runner.invoke(main, ["init"])
        result = runner.invoke(main, ["compile", "--emit", "yaml"])
        assert result.exit_code == 0
        assert "ctxpack_context" in result.output or "identity" in result.output


def test_cli_note(tmp_path: Path) -> None:
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path) as td:
        runner.invoke(main, ["init"])
        result = runner.invoke(main, ["note", "working on feature X"])
        assert result.exit_code == 0
        assert "Note saved" in result.output
        notes = (Path(td) / ".ctx" / ".session_notes").read_text()
        assert "working on feature X" in notes


def test_cli_save_no_session(tmp_path: Path) -> None:
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        runner.invoke(main, ["init"])
        result = runner.invoke(main, ["save"])
        assert result.exit_code == 0
        assert "Session saved" in result.output


def test_cli_history_empty(tmp_path: Path) -> None:
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        runner.invoke(main, ["init"])
        result = runner.invoke(main, ["history"])
        assert result.exit_code == 0
        assert "No history entries" in result.output


def test_cli_audit(tmp_path: Path) -> None:
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        runner.invoke(main, ["init"])
        result = runner.invoke(main, ["audit"])
        assert result.exit_code == 0
        assert "Total tokens" in result.output


def test_cli_prune(tmp_path: Path) -> None:
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        runner.invoke(main, ["init"])
        result = runner.invoke(main, ["prune", "--days", "30"])
        assert result.exit_code == 0
        assert "Pruned" in result.output


def test_cli_save_and_history(tmp_path: Path) -> None:
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        runner.invoke(main, ["init"])
        runner.invoke(main, ["note", "test note"])
        runner.invoke(main, ["save"])
        result = runner.invoke(main, ["history"])
        assert result.exit_code == 0
        assert "Date" in result.output


def test_cli_restore_no_history(tmp_path: Path) -> None:
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        runner.invoke(main, ["init"])
        result = runner.invoke(main, ["restore"])
        assert result.exit_code == 0
        assert "No history entries" in result.output
