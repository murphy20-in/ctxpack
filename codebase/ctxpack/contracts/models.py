from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, field_validator, model_validator


class ProjectConfig(BaseModel):
    name: str
    domain: str
    lang: list[str]
    entry_point: str | None = None
    description: str | None = None


class Conventions(BaseModel):
    naming: str | None = None
    units: str | None = None
    patterns: list[str] = Field(default_factory=list)


class Constraints(BaseModel):
    never: list[str] = Field(default_factory=list)
    always: list[str] = Field(default_factory=list)


class ActiveContext(BaseModel):
    task: str | None = None
    files: list[str] = Field(default_factory=list)
    branch: str | None = None


class SchemaCtx(BaseModel):
    project: ProjectConfig
    conventions: Conventions = Field(default_factory=Conventions)
    constraints: Constraints = Field(default_factory=Constraints)
    active_context: ActiveContext = Field(default_factory=ActiveContext)
    known_issues: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)

    @field_validator("project")
    @classmethod
    def project_must_have_name(cls, v: ProjectConfig) -> ProjectConfig:
        if not v.name.strip():
            raise ValueError("project name must not be empty")
        return v

    @field_validator("project")
    @classmethod
    def project_must_have_lang(cls, v: ProjectConfig) -> ProjectConfig:
        if not v.lang:
            raise ValueError("project must have at least one language")
        return v


class SessionContext(BaseModel):
    task: str | None = None
    active_files: list[str] = Field(default_factory=list)
    known_issues: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    git_summary: str | None = None
    shell_cmds: list[str] = Field(default_factory=list)


class SessionCtx(BaseModel):
    project_id: str
    project_name: str
    saved_at: datetime
    session_number: int
    token_count: int
    context: SessionContext

    @field_validator("token_count")
    @classmethod
    def token_count_must_be_positive(cls, v: int) -> int:
        if v < 0:
            raise ValueError("token_count must be non-negative")
        return v


class TokenBudgetConfig(BaseModel):
    reserved: int = 800
    warn_at: int = 700
    hard_limit: int = 900
    model: str = "claude-sonnet-4-6"

    @field_validator("reserved", "warn_at", "hard_limit")
    @classmethod
    def must_be_positive(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("token budget values must be positive")
        return v

    @model_validator(mode="after")
    def validate_budget_relationships(self) -> TokenBudgetConfig:
        if self.warn_at >= self.hard_limit:
            raise ValueError("warn_at must be less than hard_limit")
        if self.hard_limit < self.reserved:
            raise ValueError("hard_limit must be >= reserved")
        return self


class SessionConfig(BaseModel):
    auto_confirm: bool = False
    verify_timeout_seconds: int = 300
    history_keep_days: int = 30


class WatcherConfig(BaseModel):
    idle_minutes: int = 30


class Config(BaseModel):
    token_budget: TokenBudgetConfig = Field(default_factory=TokenBudgetConfig)
    session: SessionConfig = Field(default_factory=SessionConfig)
    watcher: WatcherConfig = Field(default_factory=WatcherConfig)
