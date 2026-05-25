# PHASE 10 — OSS PACKAGING ENGINE

## Overview

**Mode:** IMPLEMENT
**Purpose:** Prepare the ctxpack repository for public open-source release. Create all packaging files, documentation, shell installers, CI configuration, and issue/PR templates. Docs must reflect actual implementation — no aspirational content.
**Input:** INTEGRATION DIGEST (paste from Phase 9 output)
**Output:** OSS DIGEST (under 200 tokens)

---

## System Prompt

```
[MASTER SYSTEM PROMPT — paste from MASTER_SYSTEM_PROMPT.md]
[INTEGRATION DIGEST — paste the INTEGRATION DIGEST block from Phase 9 output]

CURRENT MODE: IMPLEMENT

You are operating in IMPLEMENT mode in the OSS Packaging Engine phase.
You may ONLY create packaging and documentation files. You may NOT change implementation code.
All documentation must accurately reflect the actual implementation — no aspirational features.
```

---

## RULES

1. **Docs must reflect actual implementation.** Every command, option, and behavior described in README must exist in the code. If a feature isn't implemented, don't document it.
2. **No aspirational content.** "Coming soon" sections are only allowed in a clearly marked "Roadmap" section at the end.
3. **Every command verified against repo graph.** Before documenting a command, verify the command exists in cli.py.
4. **Cross-platform verification.** Shell scripts must work on all 4 supported shells. CI must run on all 3 OS platforms.

---

## DELIVERABLES

### 1. pyproject.toml — Project Metadata and Build Configuration

```toml
[build-system]
requires = ["setuptools>=68.0"]
build-backend = "setuptools.backends._legacy:_Backend"

[project]
name = "ctxpack"
version = "0.1.0"
description = "Universal session-context manager for LLM-assisted development"
readme = "README.md"
requires-python = ">=3.11"
license = {text = "MIT"}
keywords = ["llm", "context", "session", "developer-tools", "claude"]
authors = [
    {name = "ctxpack contributors"},
]
classifiers = [
    "Development Status :: 4 - Beta",
    "Environment :: Console",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Operating System :: OS Independent",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "Topic :: Software Development",
]

dependencies = [
    "click>=8.1",
    "pyyaml>=6.0",
    "tiktoken>=0.5",
    "watchdog>=3.0",
    "rich>=13.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.4",
    "pytest-cov>=4.1",
    "pytest-mock>=3.12",
    "ruff>=0.1",
    "mypy>=1.7",
]
mcp = [
    "httpx>=0.25",
    "anyio>=3.7",
]

[project.scripts]
ctxpack-cli = "ctxpack.cli:main"
ctxpack = "ctxpack.cli:main"

[tool.setuptools.packages.find]
include = ["ctxpack*"]

[tool.setuptools.package-data]
"*" = ["py.typed"]

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "N", "UP", "B", "SIM"]
ignore = ["B008"]  # Allow function calls in default args

[tool.mypy]
strict = true
python_version = "3.11"
ignore_missing_imports = true
disallow_untyped_defs = true
disallow_any_unimported = false
warn_unused_ignores = true
warn_redundant_casts = true
no_implicit_optional = true

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
python_functions = ["test_*"]
filterwarnings = ["ignore::DeprecationWarning"]
```

### 2. README.md — Complete Project Documentation (production quality)

```markdown
# ctxpack

Universal session-context manager for LLM-assisted development.

![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)
![License MIT](https://img.shields.io/badge/license-MIT-green.svg)

## What it does

Every LLM coding session starts from zero context. You re-explain your project, your conventions, your current task, your known issues — every single time. ctxpack makes this context **persistent, portable, and deterministic**.

**The core loop:**

1. `/ctxpack init` — scaffolds `.ctx/` in your repo (one-time setup)
2. `/ctxpack` — injects saved context into your LLM at session start
3. Work with your LLM normally — ctxpack watches for session end
4. Session ends → context extracted, verified, and saved automatically
5. Next `/ctxpack` → context restored from where you left off

## Install

```bash
pip install ctxpack
ctxpack install-shell  # sets up /ctxpack alias
# restart your terminal
```

**With MCP server support:**
```bash
pip install ctxpack[mcp]
```

## Quick Start

**New repo:**
```bash
cd my-new-project
/ctxpack init           # scaffold .ctx/ with defaults
```

**Existing repo:**
```bash
cd my-existing-project
/ctxpack init           # detects language stack, creates schema
# edit .ctx/schema.ctx.yaml to describe your project
/ctxpack                # inject context at start of every session
```

**Daily use:**
```bash
/ctxpack                # start session — context injected
# ... work with LLM ...
/ctxpack note "fixed the parser bug"  # add note during session
# ... session ends (idle/close/explicit) ...  # context auto-saved
/ctxpack                # next session — context restored
```

## Commands

| Command | Description |
|---------|-------------|
| `ctxpack` (bare) | Restore session context |
| `ctxpack init` | Scaffold `.ctx/` in current directory |
| `ctxpack save` | Save current session (explicit) |
| `ctxpack note <text>` | Add note to session |
| `ctxpack audit` | Token budget breakdown |
| `ctxpack status` | Current session summary |
| `ctxpack compile` | Emit context block to stdout |
| `ctxpack restore [date]` | Restore history snapshot |
| `ctxpack history` | List all snapshots |
| `ctxpack serve` | Start MCP server (requires `ctxpack[mcp]`) |
| `ctxpack install-shell` | Install shell dispatch |

## Token Budget

ctxpack enforces a hard token budget to keep your context block small and focused.

| Level | Tokens | Meaning |
|-------|--------|---------|
| `warn_at` | 700 | Yellow warning — consider trimming |
| `reserved` | 800 | Default compilation target |
| `hard_limit` | 900 | Absolute maximum — exceeding raises error |

Context sections are dropped in priority order when over budget:
1. Project identity — **never dropped**
2. Constraints — **never dropped**
3. Active task — **never dropped**
4. Known issues — dropped oldest first
5. Active files — dropped if needed
6. Notes — dropped if needed
7. Git summary — dropped if needed
8. Conventions — dropped if needed
9. Shell commands — **always dropped first**

## Configuration

Edit `.ctx/config.yaml` to customize:

```yaml
token_budget:
  reserved: 800       # Target token count
  warn_at: 700        # Warning threshold
  hard_limit: 900     # Absolute maximum
session:
  auto_confirm: false  # Skip verify prompt (CI mode)
  verify_timeout: 300  # Auto-confirm after N seconds
  history_keep_days: 30
watcher:
  idle_minutes: 30    # End session after N minutes idle
```

## Shell Support

| Shell | Status | Notes |
|-------|--------|-------|
| bash | ✅ | Alias: `alias '/ctxpack'='ctxpack-cli'` |
| zsh | ✅ | Same alias as bash |
| fish | ✅ | Function: `function /ctxpack; ctxpack-cli $argv; end` |
| PowerShell | ✅ | Function: `Invoke-Ctxpack` |

## License

MIT — see [LICENSE](./LICENSE) for details.
```

### 3. Shell Dispatch Scripts

**shells/ctxpack.bash:**
```bash
# ctxpack — bash/zsh dispatch
# Add to ~/.bashrc or ~/.zshrc:
#   source /path/to/ctxpack/shells/ctxpack.bash

alias '/ctxpack'='ctxpack-cli'
alias 'ctxpack'='ctxpack-cli'

# Auto-completion (if click installed)
if command -v _CLICK_COMPLETE &>/dev/null; then
  eval "$(_CLICK_COMPLETE=source_bash ctxpack-cli)"
fi
```

**shells/ctxpack.zsh:** (same as bash, zsh compat)

**shells/ctxpack.fish:**
```fish
# ctxpack — fish dispatch
# Add to ~/.config/fish/config.fish:
#   source /path/to/ctxpack/shells/ctxpack.fish

function /ctxpack
  ctxpack-cli $argv
end

function ctxpack
  ctxpack-cli $argv
end
```

**shells/ctxpack.ps1:**
```powershell
# ctxpack — PowerShell dispatch
# Add to $PROFILE:
#   . C:\path\to\ctxpack\shells\ctxpack.ps1

function Invoke-Ctxpack {
  ctxpack-cli @args
}

Set-Alias -Name '/ctxpack' -Value Invoke-Ctxpack
Set-Alias -Name 'ctxpack' -Value Invoke-Ctxpack
```

### 4. CI Configuration (`.github/workflows/ci.yml`)

```yaml
name: CI
on: [push, pull_request]

jobs:
  test:
    strategy:
      matrix:
        os: [ubuntu-latest, macos-latest, windows-latest]
        python-version: ["3.11", "3.12"]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}
      - name: Install dependencies
        run: |
          pip install -e ".[dev]"
      - name: Lint with ruff
        run: ruff check ctxpack/
      - name: Type check with mypy
        run: mypy ctxpack/ --strict
      - name: Test with pytest
        run: pytest tests/ -v --cov=ctxpack --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v4
```

### 5. Issue/PR Templates

`.github/ISSUE_TEMPLATE/bug_report.md`:
```markdown
---
name: Bug report
about: Report a bug to help us improve
---

## Describe the bug
A clear description of what the bug is.

## To Reproduce
Steps to reproduce:
1. Run `/ctxpack ...`
2. See error

## Expected behavior
What should happen instead.

## Environment
- OS: [e.g. macOS 14.5]
- Shell: [e.g. zsh 5.9]
- Python: [e.g. 3.11.9]
- ctxpack version: [e.g. 0.1.0]
```

`.github/PULL_REQUEST_TEMPLATE.md`:
```markdown
## Summary
<!-- What does this PR do? -->

## Changes
- [ ] New feature / Bug fix / Refactor / Docs

## Testing
- [ ] Tests added for all new code
- [ ] `pytest tests/ -v` passes locally
- [ ] `ruff check ctxpack/` passes
- [ ] `mypy ctxpack/ --strict` passes

## ctxpack checklist
- [ ] Token budget enforcement tested
- [ ] Works on macOS + Linux + Windows
- [ ] README updated if user-facing change
```

---

## OUTPUT FORMAT

Produce all packaging files. Then produce the OSS DIGEST:

```yaml
---OSS DIGEST---
files_created:
  - pyproject.toml
  - README.md
  - CONTRIBUTING.md
  - LICENSE
  - shells/ctxpack.bash
  - shells/ctxpack.zsh
  - shells/ctxpack.fish
  - shells/ctxpack.ps1
  - .github/workflows/ci.yml
  - .github/ISSUE_TEMPLATE/bug_report.md
  - .github/PULL_REQUEST_TEMPLATE.md
shells_supported: [bash, zsh, fish, powershell]
ci_matrix: [ubuntu, macos, windows] x [3.11, 3.12]
docs_verified_against_implementation: true
no_aspirational_content: true
summary: OSS packaging complete. pyproject.toml, shell scripts, CI, issue/PR templates all in place.
---END OSS DIGEST---
```
