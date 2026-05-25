from __future__ import annotations

from pathlib import Path

from ctxpack.contracts.models import ProjectConfig, SchemaCtx
from ctxpack.extractor import ContextExtractor


class TestExtractor:
    def test_extract_no_git(self, tmp_path: Path) -> None:
        repo = tmp_path / "no_git"
        repo.mkdir()
        ctx_dir = repo / ".ctx"
        ctx_dir.mkdir()
        (ctx_dir / ".session_start").write_text("2025-01-01T00:00:00")
        extractor = ContextExtractor(repo)
        schema = SchemaCtx(project=ProjectConfig(name="test", domain="test", lang=["python"]))
        result = extractor.extract(schema)
        assert result.ok

    def test_extract_notes(self, tmp_path: Path) -> None:
        repo = tmp_path / "with_notes"
        repo.mkdir()
        ctx_dir = repo / ".ctx"
        ctx_dir.mkdir()
        notes_file = ctx_dir / ".session_notes"
        notes_file.write_text("note 1\nnote 2\n")
        extractor = ContextExtractor(repo)
        result = extractor.extract()
        assert "note 1" in result.notes
        assert "note 2" in result.notes

    def test_extract_annotations(self, tmp_path: Path) -> None:
        repo = tmp_path / "with_annotations"
        repo.mkdir()
        source = repo / "main.py"
        source.write_text("# @ctx: this is the entry point\nimport sys\n")
        extractor = ContextExtractor(repo)
        result = extractor.extract()
        assert len(result.annotations) > 0
        assert result.annotations[0]["annotation"] == "this is the entry point"

    def test_git_summarize_diff(self, tmp_path: Path) -> None:
        repo = tmp_path / "git_repo"
        repo.mkdir()
        extractor = ContextExtractor(repo)
        result = extractor.extract()
        assert result.ok
