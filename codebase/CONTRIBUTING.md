# Contributing

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Running tests

```bash
pytest tests/ -v --cov=ctxpack
```

## PR checklist

- [ ] All tests pass: `pytest tests/ -v`
- [ ] Type checks: `mypy ctxpack/ --strict`
- [ ] Lint: `ruff check ctxpack/ tests/`
- [ ] No new warnings
- [ ] Tests added for new functionality
