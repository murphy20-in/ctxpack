from __future__ import annotations

from pathlib import Path

import yaml

from ctxpack.contracts.models import Config, SessionConfig, TokenBudgetConfig, WatcherConfig


def default_config() -> Config:
    return Config(
        token_budget=TokenBudgetConfig(),
        session=SessionConfig(),
        watcher=WatcherConfig(),
    )


def load_config(path: Path) -> Config:
    if not path.exists():
        return default_config()
    raw = yaml.safe_load(path.read_text())
    if not isinstance(raw, dict):
        return default_config()
    return Config(**raw)
