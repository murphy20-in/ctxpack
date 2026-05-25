# ctxpack — Production Build & Operations Guide

## Prerequisites

| Requirement | Version |
|---|---:|
| Python | >= 3.11 |
| pip | >= 20.0 |
| Git | any |
| dpkg-deb | any (for .deb build) |

---

## 1. Environment Setup

```bash
cd /home/kaarthikeya/ctxpack/codebase
python3 -m venv .venv
.venv/bin/pip install -e ".[dev,build]"
```

Actual steps from the latest build:

```bash
cd /home/kaarthikeya/ctxpack/codebase
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/pip install build
```

---

## 2. Lint Process

```bash
.venv/bin/ruff check ctxpack/ tests/
# Expected: All checks passed!

.venv/bin/mypy ctxpack --strict
# Expected: Success: no issues found
```

---

## 3. Test Process

```bash
.venv/bin/pytest tests -v --cov=ctxpack --cov-report=term-missing
# Expected: 74 passed (62 original + 12 new CLI tests)
```

---

## 4. Build Process

```bash
.venv/bin/python3 -m build --wheel
# Output: dist/ctxpack-0.1.0-py3-none-any.whl
```

---

## 5. Debian Package Rebuild

```bash
bash build-deb.sh
# Output: debian/ctxpack_0.1.0-4_all.deb (~27K)
```

Validate the package:

```bash
dpkg-deb --info debian/ctxpack_0.1.0-4_all.deb
dpkg-deb --contents debian/ctxpack_0.1.0-4_all.deb | head -40

# Verify permissions (no group-writable files):
dpkg-deb --contents debian/ctxpack_0.1.0-4_all.deb | grep 'rw-rw' | grep -v 'lrwxrwx'
# Expected: no output
```

---

## 6. Installation

```bash
sudo dpkg -i debian/ctxpack_0.1.0-4_all.deb
sudo apt-get install -f -y
ctxpack --help
```

---

## 7. Runtime Startup & Session Lifecycle

```bash
# First time in a project:
cd /path/to/project
ctxpack init          # Creates .ctx/ structure

# Start a session (no daemon — fast, stateless):
ctxpack               # Injects context, marks session start

# Work, take notes:
ctxpack note "working on database layer"

# Save session:
ctxpack save          # Extracts context, verifies, saves atomically

# AI handoff (before starting an AI session):
ctxpack handoff --agent codex     # Generate handoff.md with context + receipt
ctxpack handoff check             # Verify handoff integrity

# Long-running watcher mode:
ctxpack watch         # Daemon with idle/commit/explicit triggers
```

---

## 8. AI Session Handoff

The handoff workflow ensures AI agents receive and acknowledge project context:

```bash
# Before opening an AI session, generate the handoff:
ctxpack handoff --agent codex

# The AI must cite the receipt in its first response:
ctxpack receipt: <hash> | project=<name>

# After the session, verify the handoff was not tampered with:
ctxpack handoff check
```

If the AI cannot cite the receipt, ctxpack context was not consumed by the session.

---

## 9. Service Management

ctxpack has no systemd service. The watcher runs as a foreground process:

```bash
ctxpack watch         # Foreground watcher (Ctrl-C to stop)
```

For background use in CI:

```bash
ctxpack --quiet       # Non-TTY mode, auto-confirms
```

---

## 10. History & Context Lifecycle

```bash
ctxpack history                       # List snapshots
ctxpack restore 2026-05-22_153000     # Restore specific snapshot
ctxpack prune --days 30               # Remove old snapshots
ctxpack audit                         # Token breakdown + drift check
```

---

## 11. Configuration

Edit `.ctx/config.yaml`:

```yaml
token_budget:
  reserved: 800
  warn_at: 700
  hard_limit: 900
  model: claude-sonnet-4-6

session:
  auto_confirm: false
  verify_timeout_seconds: 300
  history_keep_days: 30

watcher:
  idle_minutes: 30
```

---

## 12. Troubleshooting

| Problem | Solution |
|---|---:|
| `ModuleNotFoundError: No module named 'ctxpack'` | `pip install -e .` or install the .deb |
| No `.ctx/` found | Run `ctxpack init` in the project root |
| Session not saved | Ensure `ctxpack save` is called, or use `ctxpack watch` |
| History collision | Fixed in v0.1.0-4: seconds included in filenames |
| Pinned snapshot not restorable | Fixed in v0.1.0-4: restore() searches .PINNED files |
| Watcher not detecting changes | `ctxpack watch` is now separate from `ctxpack`; bare `ctxpack` doesn't start watcher |
| Token budget exceeded | Reduce content, check `ctxpack audit` for breakdown |

---

## 13. Recovery Steps

If session state is corrupted:

```bash
rm .ctx/session.yaml .ctx/.session_start .ctx/.session_notes .ctx/.saving .ctx/.commit_hook .ctx/.pending_verify
ctxpack init --force              # Re-scaffold (preserves schema.ctx.yaml by default)
ctxpack restore <latest_date>     # Restore from history
```

---

## 14. Release Workflow

```bash
# 1. Update version in:
#    - pyproject.toml
#    - debian/control
#    - debian/changelog (add new entry)
#    - build-deb.sh (PKG_VERSION)
#    - ctxpack/cli.py (version string)

# 2. Validate:
.venv/bin/ruff check ctxpack/ tests/
.venv/bin/mypy ctxpack --strict
.venv/bin/pytest tests -v

# 3. Build:
.venv/bin/python3 -m build --wheel
bash build-deb.sh

# 4. Verify package:
dpkg-deb --info debian/ctxpack_*.deb
dpkg-deb --contents debian/ctxpack_*.deb | grep 'rw-rw' | grep -v lrwx || echo "Permissions OK"

# 5. Tag and publish:
# git tag v0.1.0-4
# Upload wheel and .deb as release artifacts
```

---

## 15. Debugging Guide

```bash
# Verbose test output:
.venv/bin/pytest tests -v --tb=long

# Coverage report:
.venv/bin/pytest tests --cov=ctxpack --cov-report=html

# Single module test:
.venv/bin/pytest tests/test_cli.py -v

# Inspect package contents:
dpkg-deb --contents debian/ctxpack_*.deb

# Check installed files:
dpkg -L ctxpack
```

---

## 16. Validation Checklist

- [x] `ruff check ctxpack/ tests/` — passes
- [x] `mypy ctxpack --strict` — passes
- [x] `pytest tests -v` — 74 passed
- [x] `.venv/bin/python3 -m build --wheel` — succeeds
- [x] `bash build-deb.sh` — produces valid .deb
- [x] `dpkg-deb --info` — valid metadata
- [x] `dpkg-deb --contents` — no group-writable files
- [x] CLI smoke test: `ctxpack --help`, `ctxpack init`, `ctxpack compile`, `ctxpack audit`, `ctxpack save`, `ctxpack handoff`, `ctxpack handoff check`
- [x] No pip calls in maintainer scripts
- [x] All dependencies are hard Depends (Python >=3.11)
- [x] Watcher mypy ignore-errors removed

---

## 17. CI/CD Recommendations

```yaml
# .github/workflows/ci.yml
jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {python-version: '3.12'}
      - run: pip install -e ".[dev]"
      - run: ruff check ctxpack/ tests/
      - run: mypy ctxpack --strict

  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python: ['3.11', '3.12']
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {python-version: ${{ matrix.python }}}
      - run: pip install -e ".[dev]"
      - run: pytest tests -v --cov=ctxpack

  package:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {python-version: '3.12'}
      - run: pip install build
      - run: python -m build --wheel
      - run: bash build-deb.sh
      - run: dpkg-deb --info debian/ctxpack_*.deb
      - run: dpkg-deb --contents debian/ctxpack_*.deb | grep 'rw-rw' | grep -v lrwx && exit 1 || true
```

---

## 18. Known Limitations

- MCP server is HTTP-based, not JSON-RPC MCP protocol; suitable as utility endpoint but not standard MCP transport
- Shell history extraction reads global history files; disabled by default; privacy-sensitive in shared environments
- No `atomic_write_text` shared helper yet; history save uses atomic pattern but session save does plain write
- CLI coverage is 0% (but 12 black-box CLI tests added)
- No macOS/Windows CI matrix
- `lintian` not run (not installed in this environment)
- `.ctxignore` directory patterns work for direct children but nested patterns use fnmatch-style matching

---

## 19. Future Hardening Suggestions

- Implement shared `atomic_write_text()` helper for all persistence paths
- Implement proper `.ctxignore` gitignore-spec parser
- Add macOS/Windows CI runners
- Implement standard MCP JSON-RPC protocol for `ctxpack serve`
- Add `ctxpack shell` for project-local command logging (opt-in)
- Add `lintian` to CI pipeline
- Implement session compression (dedup repeated content across sessions)
- Add structured logging with configurable levels
