from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from ctxpack.contracts.type_aliases import DriftWarningType, SessionEndTrigger


class DriftWarning(BaseModel):
    type: DriftWarningType
    message: str
    file: Path | None = None


class DeterministicResult(BaseModel):
    ok: bool
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    deterministic_hash: str | None = None


class CompileResult(DeterministicResult):
    sections_kept: list[dict[str, Any]] = Field(default_factory=list)
    sections_dropped: list[dict[str, Any]] = Field(default_factory=list)
    total_tokens: int = 0
    budget: int = 0
    context_str: str = ""


class VerifyResult(DeterministicResult):
    confirmed: bool = False
    edited: bool = False
    skipped: bool = False
    timed_out: bool = False
    token_used: int = 0
    token_budget: int = 0
    diff_summary: str | None = None


class ExtractResult(DeterministicResult):
    changed_files: list[str] = Field(default_factory=list)
    annotations: list[dict[str, Any]] = Field(default_factory=list)
    shell_commands: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    detected_errors: list[str] = Field(default_factory=list)
    git_summary: str | None = None
    current_branch: str | None = None


class StartResult(DeterministicResult):
    repo_path: Path | None = None
    injection_mode: str | None = None
    drift_warnings: list[DriftWarning] = Field(default_factory=list)
    token_count: int = 0


class SaveResult(DeterministicResult):
    path: Path | None = None
    token_count: int = 0
    trigger: SessionEndTrigger | None = None
    history_path: Path | None = None


class AuditResult(DeterministicResult):
    sections: list[dict[str, Any]] = Field(default_factory=list)
    total_tokens: int = 0
    drift_warnings: list[DriftWarning] = Field(default_factory=list)


class ScaffoldResult(DeterministicResult):
    created: list[Path] = Field(default_factory=list)
    language: str = "unknown"


class HandoffResult(DeterministicResult):
    path: Path | None = None
    state_path: Path | None = None
    agent: str = "generic"
    context_hash: str = ""
    handoff_hash: str = ""
    token_count: int = 0
    budget: int = 0
    sections_kept: int = 0
    sections_dropped: int = 0


class DetectResult(DeterministicResult):
    language: str = "unknown"
    stack_files: dict[str, list[str]] = Field(default_factory=dict)
