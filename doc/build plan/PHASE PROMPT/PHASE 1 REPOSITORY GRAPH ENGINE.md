# PHASE 1 — REPOSITORY GRAPH ENGINE

## Overview

**Mode:** CONTRACT
**Purpose:** Generate a deterministic repository structure with ownership model, dependency rules, and mutability zones. Every file, every import, every dependency is declared upfront before any implementation.
**Input:** SPEC DIGEST (paste from Phase 0 output)
**Output:** REPO GRAPH DIGEST (under 200 tokens)

---

## System Prompt

```
[MASTER SYSTEM PROMPT — paste from MASTER_SYSTEM_PROMPT.md]
[SPEC DIGEST — paste the SPEC DIGEST block from Phase 0 output]

CURRENT MODE: CONTRACT

You are operating in CONTRACT mode in the Repository Graph Engine phase.
You may ONLY define the repository structure, ownership model, dependency rules, and mutability zones.
You may NOT write implementations, tests, or specifications.
```

---

## GOAL

Generate a complete, deterministic repository graph showing every file that will exist in ctxpack, its imports/exports, its runtime role, its ownership, and its allowed dependencies. This graph is the architectural blueprint — no file may be created outside it.

---

## DELIVERABLES

### 1. repo_graph.yaml — Complete File Graph

Define EVERY file that will exist in the ctxpack repository:

```yaml
repo_graph:
  # ── Core Package ──────────────────────────────────────────
  ctxpack/__init__.py:
    imports: []
    exports: ["__version__"]
    owned_types: []
    mutable: true
    runtime_role: "package init"
    allowed_dependencies: []

  ctxpack/cli.py:
    imports:
      - click
      - ctxpack.init
      - ctxpack.session
      - ctxpack.audit
      - ctxpack.config
      - ctxpack.mcp_server
    exports: ["main", "cli"]
    owned_types: []
    mutable: true
    runtime_role: "entry_point"
    allowed_dependencies:
      - init
      - session
      - audit
      - config
      - mcp_server

  ctxpack/init.py:
    imports:
      - pathlib.Path
      - ctxpack.models.schema
      - yaml
    exports: ["InitEngine", "scaffold", "detect_language_stack"]
    owned_types: ["ScaffoldResult"]
    mutable: true
    runtime_role: "startup"
    allowed_dependencies:
      - models

  ctxpack/session.py:
    imports:
      - pathlib.Path
      - ctxpack.compiler
      - ctxpack.extractor
      - ctxpack.verifier
      - ctxpack.watcher
      - ctxpack.history
      - ctxpack.models
    exports: ["SessionManager", "StartResult"]
    owned_types: ["StartResult", "DriftWarning"]
    mutable: true
    runtime_role: "orchestrator"
    allowed_dependencies:
      - compiler
      - extractor
      - verifier
      - watcher
      - history
      - models

  ctxpack/compiler.py:
    imports:
      - ctxpack.models.schema
      - ctxpack.models.session
      - ctxpack.config
      - tiktoken
    exports: ["ContextCompiler", "CompiledContext", "ContextTooLargeError"]
    owned_types: ["CompiledContext", "ContextTooLargeError", "Section"]
    mutable: true
    runtime_role: "core_compiler"
    allowed_dependencies:
      - models
      - config

  ctxpack/extractor.py:
    imports:
      - pathlib.Path
      - ctxpack.models.schema
      - ctxpack.models.session
      - datetime
      - subprocess
    exports: ["ContextExtractor", "GitHelper", "ExtractResult"]
    owned_types: ["ExtractResult"]
    mutable: true
    runtime_role: "context_collector"
    allowed_dependencies:
      - models

  ctxpack/verifier.py:
    imports:
      - ctxpack.models.session
      - ctxpack.config
      - rich
    exports: ["SessionVerifier", "VerifyResult"]
    owned_types: ["VerifyResult"]
    mutable: true
    runtime_role: "tui"
    allowed_dependencies:
      - models
      - config

  ctxpack/watcher.py:
    imports:
      - pathlib.Path
      - threading
      - signal
      - watchdog
    exports: ["SessionWatcher", "IdleHandler"]
    owned_types: []
    mutable: true
    runtime_role: "background_daemon"
    allowed_dependencies: []

  ctxpack/history.py:
    imports:
      - pathlib.Path
      - ctxpack.models.session
      - shutil
    exports: ["HistoryManager", "HistoryEntry"]
    owned_types: ["HistoryEntry"]
    mutable: true
    runtime_role: "archive_manager"
    allowed_dependencies:
      - models

  ctxpack/audit.py:
    imports:
      - ctxpack.compiler
      - ctxpack.config
      - rich
    exports: ["AuditEngine", "AuditResult"]
    owned_types: ["AuditResult"]
    mutable: true
    runtime_role: "diagnostic"
    allowed_dependencies:
      - compiler
      - config

  ctxpack/config.py:
    imports:
      - pathlib.Path
      - yaml
    exports: ["Config", "load_config", "default_config"]
    owned_types: ["Config"]
    mutable: true
    runtime_role: "configuration"
    allowed_dependencies: []

  ctxpack/mcp_server.py:
    imports:
      - ctxpack.compiler
      - ctxpack.config
      - http.server (optional)
    exports: ["MCPServer", "start_server"]
    owned_types: ["MCPServerConfig"]
    mutable: true
    runtime_role: "optional_server"
    allowed_dependencies:
      - compiler
      - config

  ctxpack/installer.py:
    imports:
      - pathlib.Path
      - shutil
    exports: ["ShellInstaller", "InstallResult"]
    owned_types: ["InstallResult", "ShellType"]
    mutable: true
    runtime_role: "setup"
    allowed_dependencies: []

  # ── Models Subpackage ─────────────────────────────────────
  ctxpack/models/__init__.py:
    imports: []
    exports: ["SchemaCtx", "SessionCtx", "ProjectConfig", "ActiveContext", "Constraints"]
    owned_types: []
    mutable: true
    runtime_role: "package init"
    allowed_dependencies: []

  ctxpack/models/schema.py:
    imports:
      - pydantic.BaseModel
      - pydantic.Field
      - pydantic.field_validator
      - typing
    exports: ["SchemaCtx", "ProjectConfig", "ActiveContext", "Constraints"]
    owned_types: ["SchemaCtx", "ProjectConfig", "ActiveContext", "Constraints"]
    mutable: true
    runtime_role: "data_model"
    allowed_dependencies: []

  ctxpack/models/session.py:
    imports:
      - pydantic.BaseModel
      - pydantic.Field
      - datetime
    exports: ["SessionCtx", "SessionContext"]
    owned_types: ["SessionCtx", "SessionContext"]
    mutable: true
    runtime_role: "data_model"
    allowed_dependencies: []

  # ── Shell Scripts ─────────────────────────────────────────
  shells/ctxpack.bash:
    imports: []
    exports: []
    owned_types: []
    mutable: true
    runtime_role: "shell_dispatch"
    allowed_dependencies: []

  shells/ctxpack.zsh:
    imports: []
    exports: []
    owned_types: []
    mutable: true
    runtime_role: "shell_dispatch"
    allowed_dependencies: []

  shells/ctxpack.fish:
    imports: []
    exports: []
    owned_types: []
    mutable: true
    runtime_role: "shell_dispatch"
    allowed_dependencies: []

  shells/ctxpack.ps1:
    imports: []
    exports: []
    owned_types: []
    mutable: true
    runtime_role: "shell_dispatch"
    allowed_dependencies: []
```

### 2. ownership_map.yaml — Subsystem Ownership

```yaml
ownership_map:
  subsystems:
    core:
      owner: "compiler"
      files:
        - ctxpack/compiler.py
        - ctxpack/audit.py
      mutation_boundary: "read_only_interface"
      validator: "mypy --strict"

    session_lifecycle:
      owner: "session_manager"
      files:
        - ctxpack/session.py
        - ctxpack/watcher.py
        - ctxpack/extractor.py
        - ctxpack/verifier.py
        - ctxpack/history.py
      mutation_boundary: "orchestrator_controlled"
      validator: "pytest + mypy"

    scaffolding:
      owner: "init_engine"
      files:
        - ctxpack/init.py
        - ctxpack/installer.py
      mutation_boundary: "one_time_setup"
      validator: "pytest"

    configuration:
      owner: "config_system"
      files:
        - ctxpack/config.py
        - ctxpack/models/
      mutation_boundary: "schema_controlled"
      validator: "mypy --strict + pydantic"

    optional_servers:
      owner: "mcp_integration"
      files:
        - ctxpack/mcp_server.py
      mutation_boundary: "interface_isolation"
      validator: "pytest (if httpx installed)"

    packaging:
      owner: "release_management"
      files:
        - pyproject.toml
        - shells/*
        - .github/*
        - README.md
        - CONTRIBUTING.md
      mutation_boundary: "doc_review"
      validator: "manual review"
```

### 3. mutable_zones.yaml — Mutability Classification

```yaml
mutable_zones:
  frozen_modules:
    description: "Never modify after Phase 4. Immutable architecture decisions."
    modules:
      - ctxpack/compiler.py  # Once implemented, interfaces locked
      - ctxpack/models/      # Once defined, schemas locked
      - ctxpack/config.py    # Once defined, config structs locked

  mutable_modules:
    description: "Can be modified during implementation phases."
    modules:
      - ctxpack/cli.py
      - ctxpack/init.py
      - ctxpack/session.py
      - ctxpack/extractor.py
      - ctxpack/verifier.py
      - ctxpack/watcher.py
      - ctxpack/history.py
      - ctxpack/audit.py
      - ctxpack/mcp_server.py
      - ctxpack/installer.py
      - shells/*

  restricted_modules:
    description: "Can only be read, not modified (except during their designated repair phase)."
    modules:
      - doc/*  # Documentation is read-only except Phase 10

  generated_modules:
    description: "Auto-generated by phases. Do not hand-edit."
    modules:
      - tests/*  # Generated by Phase 3, modified by Phase 6 repair
```

### 4. dependency_rules.yaml — Dependency Constraints

```yaml
dependency_rules:
  allowed_import_directions:
    - rule: "compiler.py may import models/ and config.py only"
      enforce: "mypy --strict import verification"
    - rule: "watcher.py may NOT import compiler.py, verifier.py, or mcp_server.py"
      enforce: "import cycle analyzer"
    - rule: "verifier.py may NOT import watcher.py or mcp_server.py"
      enforce: "import cycle analyzer"
    - rule: "mcp_server.py must be isolated behind a minimal interface"
      enforce: "code review"

  forbidden_cycles:
    description: "The dependency graph must remain a DAG"
    cycles:
      - "compiler.py ⇄ session.py (compiler must be importable by session, not vice versa)"
      - "verifier.py ⇄ extractor.py (verifier receives data, does not call extractor)"
      - "watcher.py ⇄ any lifecycle module (watcher is trigger-only, no reverse calls)"

  runtime_dependency_constraints:
    - rule: "Compiler must work without watcher, verifier, or MCP server"
      criticality: "hard"
    - rule: "init.py must work without session.py (first-time setup before any session)"
      criticality: "hard"
    - rule: "MCP server must fail gracefully with 'install httpx' message if missing"
      criticality: "soft"

  platform_specific_constraints:
    - rule: "signal.SIGHUP is Unix-only — watcher must handle MissingSignalError on Windows"
      platforms: ["Windows"]
    - rule: "Path('/') vs Path('C:\\') — all paths use pathlib, never os.path"
      platforms: ["all"]
    - rule: "Shell scripts have LF line endings — .gitattributes handles normalization"
      platforms: ["Windows"]
```

### 5. ARCHITECTURE_INDEX.md — Module Reference

```markdown
# ctxpack — Architecture Index

## Module Reference

### `ctxpack/cli.py`
- **Purpose:** Command-line entry point for all user interactions
- **Public interfaces:** `main()` (click group), subcommand functions
- **Ownership:** session_manager
- **Runtime criticality:** CRITICAL — entry point for all operations

### `ctxpack/init.py`
- **Purpose:** Scaffold .ctx/ directory in empty repositories
- **Public interfaces:** `scaffold()`, `detect_language_stack()`
- **Ownership:** init_engine
- **Runtime criticality:** HIGH — first command new users run

### `ctxpack/session.py`
- **Purpose:** Orchestrate session start and end lifecycle
- **Public interfaces:** `SessionManager.start()`, `StartResult`
- **Ownership:** session_manager
- **Runtime criticality:** CRITICAL — core orchestration

### `ctxpack/compiler.py`
- **Purpose:** Pure-function context compilation with token budget enforcement
- **Public interfaces:** `ContextCompiler.compile()`, `ContextCompiler.emit_*()`
- **Ownership:** core
- **Runtime criticality:** CRITICAL — pure core, no side effects allowed

### `ctxpack/extractor.py`
- **Purpose:** End-of-session context extraction from repo state
- **Public interfaces:** `ContextExtractor.extract()`, `GitHelper`
- **Ownership:** session_lifecycle
- **Runtime criticality:** HIGH — data source for all session context

### `ctxpack/verifier.py`
- **Purpose:** Rich TUI verify prompt for session end confirmation
- **Public interfaces:** `SessionVerifier.verify()`
- **Ownership:** session_lifecycle
- **Runtime criticality:** MEDIUM — UI layer, non-TTY auto-confirms

### `ctxpack/watcher.py`
- **Purpose:** Background daemon for session end detection
- **Public interfaces:** `SessionWatcher.start()`, `SessionWatcher.stop()`
- **Ownership:** session_lifecycle
- **Runtime criticality:** MEDIUM — daemon thread, never blocks main

### `ctxpack/history.py`
- **Purpose:** Session snapshot archival and retrieval
- **Public interfaces:** `HistoryManager.save/restore/list/prune/pin`
- **Ownership:** session_lifecycle
- **Runtime criticality:** HIGH — persistent state management

### `ctxpack/audit.py`
- **Purpose:** Token budget analysis and stale detection
- **Public interfaces:** `AuditEngine.audit()`
- **Ownership:** core
- **Runtime criticality:** MEDIUM — diagnostic tool

### `ctxpack/config.py`
- **Purpose:** Configuration loading and defaults
- **Public interfaces:** `Config`, `load_config()`, `default_config()`
- **Ownership:** configuration
- **Runtime criticality:** HIGH — used by almost every module

### `ctxpack/mcp_server.py`
- **Purpose:** Optional MCP protocol server for IDE integration
- **Public interfaces:** `MCPServer`, `start_server()`
- **Ownership:** optional_servers
- **Runtime criticality:** LOW — optional component

### `ctxpack/installer.py`
- **Purpose:** Post-install shell setup
- **Public interfaces:** `ShellInstaller.install/uninstall`
- **Ownership:** scaffolding
- **Runtime criticality:** LOW — one-time setup

### `ctxpack/models/schema.py`
- **Purpose:** Pydantic v2 model for schema.ctx.yaml
- **Public interfaces:** `SchemaCtx`, `ProjectConfig`, `ActiveContext`, `Constraints`
- **Ownership:** configuration
- **Runtime criticality:** CRITICAL — foundation of all data

### `ctxpack/models/session.py`
- **Purpose:** Pydantic v2 model for session.yaml
- **Public interfaces:** `SessionCtx`, `SessionContext`
- **Ownership:** configuration
- **Runtime criticality:** CRITICAL — foundation of all session data
```

---

## OUTPUT FORMAT

Produce all 5 files with full content. Then produce the REPO GRAPH DIGEST:

```yaml
---REPO GRAPH DIGEST---
files_registered: 18
subsystems: 6
frozen_modules: [compiler.py, models/, config.py]
mutable_modules: [cli.py, session.py, extractor.py, verifier.py, watcher.py, history.py, audit.py, mcp_server.py, init.py, installer.py, shells/*]
dependency_rules: 12
circular_deps: 0
key_architectural_decisions:
  - compiler is pure (zero I/O deps)
  - watcher isolated (no compiler/verifier deps)
  - MCP optional behind interface
  - models are frozen after Phase 2
---END REPO GRAPH DIGEST---
```
