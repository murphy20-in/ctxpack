from __future__ import annotations

import datetime

import pytest
from pydantic import ValidationError

from ctxpack.contracts.models import (
    Config,
    Constraints,
    ProjectConfig,
    SchemaCtx,
    SessionConfig,
    SessionContext,
    SessionCtx,
    TokenBudgetConfig,
    WatcherConfig,
)
from ctxpack.contracts.results import DriftWarning


class TestSchemaCtx:
    def test_schema_valid_full(self, full_schema: SchemaCtx) -> None:
        assert full_schema.project.name == "test-project"
        assert len(full_schema.project.lang) == 2
        assert len(full_schema.known_issues) == 2
        assert full_schema.active_context.task is not None

    def test_schema_valid_minimal(self) -> None:
        schema = SchemaCtx(
            project=ProjectConfig(name="minimal", domain="test", lang=["python"])
        )
        assert schema.project.name == "minimal"
        assert schema.conventions.naming is None

    def test_schema_invalid_missing_name(self) -> None:
        with pytest.raises(ValidationError):
            SchemaCtx(
                project=ProjectConfig(name="", domain="test", lang=["python"])
            )

    def test_schema_invalid_empty_lang(self) -> None:
        with pytest.raises(ValidationError):
            SchemaCtx(
                project=ProjectConfig(name="test", domain="test", lang=[])
            )


class TestSessionCtx:
    def test_session_valid_full(self, valid_session: SessionCtx) -> None:
        assert valid_session.project_id == "abc123"
        assert valid_session.token_count == 450
        assert valid_session.context.task == "writing tests"

    def test_session_token_count_negative(self) -> None:
        with pytest.raises(ValidationError):
            SessionCtx(
                project_id="abc",
                project_name="test",
                saved_at=datetime.datetime(2025, 1, 1),
                session_number=1,
                token_count=-1,
                context=SessionContext(),
            )


class TestConstraints:
    def test_constraints_default_factory(self) -> None:
        c = Constraints()
        assert c.never == []
        assert c.always == []


class TestConfig:
    def test_config_defaults(self) -> None:
        cfg = Config()
        assert cfg.token_budget.reserved == 800
        assert cfg.session.auto_confirm is False
        assert cfg.watcher.idle_minutes == 30

    def test_config_custom_values(self) -> None:
        cfg = Config(
            token_budget=TokenBudgetConfig(reserved=500, warn_at=400, hard_limit=600),
            session=SessionConfig(
                auto_confirm=True, verify_timeout_seconds=120, history_keep_days=7
            ),
            watcher=WatcherConfig(idle_minutes=15),
        )
        assert cfg.token_budget.reserved == 500
        assert cfg.session.auto_confirm is True
        assert cfg.watcher.idle_minutes == 15


class TestTokenBudgetConfig:
    def test_warn_at_less_than_hard_limit(self) -> None:
        with pytest.raises(ValidationError):
            TokenBudgetConfig(reserved=500, warn_at=600, hard_limit=550)

    def test_hard_limit_gte_reserved(self) -> None:
        with pytest.raises(ValidationError):
            TokenBudgetConfig(reserved=800, warn_at=700, hard_limit=700)


class TestDriftWarning:
    def test_drift_warning_creation(self, drift_warning: DriftWarning) -> None:
        assert drift_warning.type == "stale_file"
        assert drift_warning.file is not None
        assert drift_warning.file.name == "missing.py"
