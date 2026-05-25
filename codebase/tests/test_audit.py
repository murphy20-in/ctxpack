from __future__ import annotations

from pathlib import Path

from ctxpack.audit import audit
from ctxpack.contracts.models import (
    ActiveContext,
    Config,
    ProjectConfig,
    SchemaCtx,
    SessionContext,
    SessionCtx,
)


class TestAudit:
    def test_audit_token_breakdown(self) -> None:
        schema = SchemaCtx(
            project=ProjectConfig(name="test", domain="test", lang=["python"]),
            active_context=ActiveContext(task="testing audit"),
        )
        session = SessionCtx(
            project_id="abc",
            project_name="test",
            saved_at=__import__("datetime").datetime(2025, 1, 1),
            session_number=1,
            token_count=100,
            context=SessionContext(task="testing audit"),
        )
        cfg = Config()
        result = audit(schema, session, cfg)
        assert result.ok
        assert result.total_tokens > 0
        assert len(result.sections) > 0

    def test_audit_stale_file(self, tmp_path: Path) -> None:
        schema = SchemaCtx(
            project=ProjectConfig(name="test", domain="test", lang=["python"]),
        )
        session = SessionCtx(
            project_id="abc",
            project_name="test",
            saved_at=__import__("datetime").datetime(2025, 1, 1),
            session_number=1,
            token_count=50,
            context=SessionContext(active_files=["missing_file.py"]),
        )
        cfg = Config()
        result = audit(schema, session, cfg, repo_root=tmp_path)
        stale = [w for w in result.drift_warnings if w.type == "stale_file"]
        assert len(stale) > 0

    def test_audit_resolved_issue(self) -> None:
        schema = SchemaCtx(
            project=ProjectConfig(name="test", domain="test", lang=["python"]),
            known_issues=["issue-1"],
        )
        session = SessionCtx(
            project_id="abc",
            project_name="test",
            saved_at=__import__("datetime").datetime(2025, 1, 1),
            session_number=1,
            token_count=50,
            context=SessionContext(),
        )
        cfg = Config()
        result = audit(schema, session, cfg)
        assert result.ok

    def test_audit_stale_schema(self, tmp_path: Path) -> None:
        schema = SchemaCtx(
            project=ProjectConfig(name="test", domain="test", lang=["python"]),
        )
        session = SessionCtx(
            project_id="abc",
            project_name="test",
            saved_at=__import__("datetime").datetime(2025, 1, 1),
            session_number=1,
            token_count=50,
            context=SessionContext(),
        )
        cfg = Config()
        ctx_dir = tmp_path / ".ctx"
        ctx_dir.mkdir()
        schema_file = ctx_dir / "schema.ctx.yaml"
        schema_file.write_text("project:\n  name: test\n  domain: test\n  lang: [python]\n")
        import os
        old_time = __import__("datetime").datetime(2020, 1, 1).timestamp()
        os.utime(str(schema_file), (old_time, old_time))
        result = audit(schema, session, cfg, repo_root=tmp_path)
        stale = [w for w in result.drift_warnings if w.type == "stale_schema"]
        assert len(stale) > 0
