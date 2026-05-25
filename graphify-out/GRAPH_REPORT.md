# Graph Report - .  (2026-05-22)

## Corpus Check
- 100 files · ~65,806 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 514 nodes · 893 edges · 47 communities (23 shown, 24 thin omitted)
- Extraction: 77% EXTRACTED · 23% INFERRED · 0% AMBIGUOUS · INFERRED: 201 edges (avg confidence: 0.56)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- [[_COMMUNITY_Contracts & Validation|Contracts & Validation]]
- [[_COMMUNITY_Audit & CLI Commands|Audit & CLI Commands]]
- [[_COMMUNITY_Architecture Decision Records|Architecture Decision Records]]
- [[_COMMUNITY_Core CLI & Compilation|Core CLI & Compilation]]
- [[_COMMUNITY_Build Phases & Fixes|Build Phases & Fixes]]
- [[_COMMUNITY_Error Types & Exceptions|Error Types & Exceptions]]
- [[_COMMUNITY_Engine Modes Design|Engine Modes Design]]
- [[_COMMUNITY_Context Extractor|Context Extractor]]
- [[_COMMUNITY_Session Manager|Session Manager]]
- [[_COMMUNITY_Session Watcher|Session Watcher]]
- [[_COMMUNITY_History Manager|History Manager]]
- [[_COMMUNITY_Compiler Tests|Compiler Tests]]
- [[_COMMUNITY_Session Verifier|Session Verifier]]
- [[_COMMUNITY_Result Types|Result Types]]
- [[_COMMUNITY_Compiler Module|Compiler Module]]
- [[_COMMUNITY_MCP Server|MCP Server]]
- [[_COMMUNITY_Shell Installer|Shell Installer]]
- [[_COMMUNITY_Init Tests|Init Tests]]
- [[_COMMUNITY_Token Budget & Config|Token Budget & Config]]
- [[_COMMUNITY_Init & Scaffold|Init & Scaffold]]
- [[_COMMUNITY_Config Module|Config Module]]
- [[_COMMUNITY_PowerShell Integration|PowerShell Integration]]
- [[_COMMUNITY_Crescendo Build Chain|Crescendo Build Chain]]
- [[_COMMUNITY_Build Pipeline & Audit|Build Pipeline & Audit]]
- [[_COMMUNITY_AI Session State|AI Session State]]
- [[_COMMUNITY_Debian postinst|Debian postinst]]
- [[_COMMUNITY_Debian prerm|Debian prerm]]
- [[_COMMUNITY_MCP Server Duplicate|MCP Server Duplicate]]
- [[_COMMUNITY_Shell Installer Ref|Shell Installer Ref]]
- [[_COMMUNITY_MCP HTTP Endpoints|MCP HTTP Endpoints]]
- [[_COMMUNITY_CLI Entry Point|CLI Entry Point]]
- [[_COMMUNITY_Master System Prompt|Master System Prompt]]
- [[_COMMUNITY_Project Root|Project Root]]
- [[_COMMUNITY_Command Reference|Command Reference]]
- [[_COMMUNITY_Configuration Docs|Configuration Docs]]
- [[_COMMUNITY_Engine Mode Overview|Engine Mode Overview]]
- [[_COMMUNITY_Module Dependency|Module Dependency]]
- [[_COMMUNITY_Failure Scenarios|Failure Scenarios]]
- [[_COMMUNITY_PR Checklist|PR Checklist]]
- [[_COMMUNITY_Drift Warning|Drift Warning]]

## God Nodes (most connected - your core abstractions)
1. `SessionManager` - 29 edges
2. `SchemaCtx` - 22 edges
3. `SessionContext` - 21 edges
4. `SessionManager` - 21 edges
5. `Config` - 20 edges
6. `TokenBudgetConfig` - 18 edges
7. `TestIntegration` - 17 edges
8. `SessionCtx` - 17 edges
9. `ProjectConfig` - 16 edges
10. `TestSchemaCtx` - 15 edges

## Surprising Connections (you probably didn't know these)
- `Core Loop (5 steps)` --realizes_core_loop--> `SessionManager`  [INFERRED]
  codebase_crescendo_prompt.md → codebase/ctxpack/session.py
- `Atomic Writes Pattern (tmp+fsync+rename)` --specifies_atomic_write_pattern--> `HistoryManager`  [INFERRED]
  codebase_crescendo_prompt.md → codebase/ctxpack/history.py
- `Token Budget Enforcement (800/900)` --specifies_budget_model--> `TokenBudgetConfig`  [INFERRED]
  codebase_crescendo_prompt.md → codebase/ctxpack/contracts/models.py
- `Token Budget Enforcement (800/900)` --specifies_token_limits--> `Token Limit Constants (800/700/900)`  [INFERRED]
  codebase_crescendo_prompt.md → codebase/ctxpack/contracts/constants.py
- `Session End Detection Cascade` --specifies_detection_logic--> `SessionWatcher`  [INFERRED]
  codebase_crescendo_prompt.md → codebase/ctxpack/watcher.py

## Hyperedges (group relationships)
- **Context Compilation Pipeline** — compiler_make_sections, compiler_compile, compiler_compiledcontext, compiler_emit_yaml, compiler_emit_system_prompt, compiler_emit_mcp_response [INFERRED 0.90]
- **Drift Monitoring System** — audit_function, audit_drift_warning, session_sessionmanager, verifier_sessionverifier [INFERRED 0.75]
- **Specification Foundation Layer** — spec_immutability_rule, system_invariants, failure_matrix, repo_graph_blueprint [EXTRACTED 0.90]
- **13-Phase Crescendo Build Pipeline** — phase_0_spec_lock, phase_1_repo_graph, phase_2_contract, phase_3_test_synthesis, phase_4_minimal_impl, phase_5_static_validation, phase_6_repair, phase_7_state_compression, phase_8_vertical_slice, phase_9_integration, phase_10_oss_packaging, phase_11_hardening, phase_12_final_pr [EXTRACTED 1.00]
- **Session Lifecycle State Machine Flow** — state_machine, session_manager, session_watcher, session_lifecycle [EXTRACTED 1.00]
- **Three-Tier Memory Architecture** — three_tier_memory, token_budget, priority_eviction, drift_detection [EXTRACTED 1.00]
- **Session Save Pipeline (extract → compile → verify → save)** — context_extractor, context_compiler, session_verifier, history_manager [EXTRACTED 1.00]
- **Session Lifecycle Pipeline** — readme_core_loop, session_sessionmanager, watcher_sessionwatcher, extractor_contextextractor, verifier_sessionverifier, history_historymanager, compiler_compile [INFERRED 0.85]
- **Session Lifecycle System** — session_sessionmanager, watcher_sessionwatcher, history_historymanager, models_sessionctx, results_startresult, results_saveresult, type_aliases_sessionendtrigger [EXTRACTED 1.00]
- **Token Budget Enforcement System** — models_tokenbudgetconfig, constants_tokenlimits, errors_contexttoolargeerror, crescendo_prompt_token_budget, results_compileresult [EXTRACTED 1.00]
- **Project Scaffold System** — init_scaffold, init_detect_language_stack, cli_init_command, models_schemactx, constants_ctxdir [EXTRACTED 1.00]
- **full init-compile-save-restore flow** — test_integration, scaffold_init, compiler_module, historymanager, context_extractor, schemaxctx_model, sessionctx_model, config_model [EXTRACTED 1.00]
- **ctxpack PR readiness audit issues** — doc_audit, blocker_b1, blocker_b2, blocker_b3, blocker_b4, blocker_b5, audit_fix_phases [EXTRACTED 1.00]
- **shared conftest fixtures** — conftest, test_models, test_compiler, test_audit, test_integration, schemaxctx_model, sessionctx_model, driftwarning_model [EXTRACTED 1.00]

## Communities (47 total, 24 thin omitted)

### Community 0 - "Contracts & Validation"
Cohesion: 0.1
Nodes (28): BaseModel, ActiveContext, Config, Constraints, Conventions, must_be_positive(), project_must_have_lang(), project_must_have_name() (+20 more)

### Community 1 - "Audit & CLI Commands"
Cohesion: 0.07
Nodes (45): audit.py - Context audit with drift detection, audit(), cli.py - CLI entry point using click, audit_cmd(), compile(), _find_repo_root(), history(), init() (+37 more)

### Community 2 - "Architecture Decision Records"
Cohesion: 0.06
Nodes (49): ADR-005: Atomic Writes for All Saves, ADR-001: Digests Under 200 Tokens, ADR-002: Engine Mode Isolation, ADR-006: Git-Relative Paths Only, ADR-007: Priority-Based Token Eviction, ADR-004: Pure Compiler Core, ADR-003: Spec Immutability, Architecture Decision Log (+41 more)

### Community 3 - "Core CLI & Compilation"
Cohesion: 0.05
Nodes (47): Drift Detection, audit Function, compile CLI command, init CLI command, main CLI group, save CLI command, compile Function, CompiledContext Dataclass (+39 more)

### Community 4 - "Build Phases & Fixes"
Cohesion: 0.08
Nodes (24): audit, fix order recommendation, B-1 save calls start, B-2 restore is stub, B-3 watch is stub, B-4 file ownership baked, B-5 postinst pip as root, CLI commands (+16 more)

### Community 5 - "Error Types & Exceptions"
Cohesion: 0.13
Nodes (18): AtomicWriteError, ConfigError, ContextTooLargeError, ContractViolationError, CtxpackError, GitOperationError, MCPError, Configuration loading or validation error. (+10 more)

### Community 6 - "Engine Modes Design"
Cohesion: 0.1
Nodes (26): Pure-Function Compiler Design, Daemon Thread Watcher Design, AUDIT Engine Mode, COMPRESS Engine Mode, CONTRACT Engine Mode, IMPLEMENT Engine Mode, REPAIR Engine Mode, TEST Engine Mode (+18 more)

### Community 7 - "Context Extractor"
Cohesion: 0.14
Nodes (3): ContextExtractor, GitHelper, TestExtractor

### Community 10 - "History Manager"
Cohesion: 0.17
Nodes (4): HistoryEntry, HistoryManager, _make_session(), TestHistory

### Community 11 - "Compiler Tests"
Cohesion: 0.29
Nodes (4): _full_session(), _minimal_schema(), TestCompile, TestEmit

### Community 12 - "Session Verifier"
Cohesion: 0.2
Nodes (3): SessionVerifier, _make_session(), TestVerifier

### Community 13 - "Result Types"
Cohesion: 0.47
Nodes (9): AuditResult, CompileResult, DetectResult, DeterministicResult, ExtractResult, SaveResult, ScaffoldResult, StartResult (+1 more)

### Community 14 - "Compiler Module"
Cohesion: 0.4
Nodes (8): compile(), CompiledContext, count_tokens(), emit_mcp_response(), emit_system_prompt(), emit_yaml(), make_sections(), Section

### Community 18 - "Token Budget & Config"
Cohesion: 0.33
Nodes (7): Token Limit Constants (800/700/900), 9 Context Priority Levels, Token Budget Enforcement (800/900), ContextTooLargeError, Config, TokenBudgetConfig, CompileResult

### Community 23 - "Crescendo Build Chain"
Cohesion: 0.67
Nodes (3): 13-Phase Crescendo Build Chain, Digest Handoff Mechanism, Rationale: One Mode Per Phase Prevents Scope Creep

### Community 24 - "Build Pipeline & Audit"
Cohesion: 0.67
Nodes (3): 7-Stage Build Pipeline, Compiler Must Be Pure (Zero I/O), Final Audit: 62 tests pass, .deb built

## Knowledge Gaps
- **94 isolated node(s):** `Universal session-context manager for LLM-assisted development.`, `Scaffold .ctx/ directory in current repository.`, `Compile and emit context block.`, `Show current session status.`, `Append a note to the session.` (+89 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **24 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `SessionManager` connect `Session Manager` to `Contracts & Validation`, `Audit & CLI Commands`, `Context Extractor`, `Session Watcher`, `History Manager`, `Session Verifier`, `Result Types`, `Compiler Module`, `MCP Server`?**
  _High betweenness centrality (0.117) - this node is a cross-community bridge._
- **Why does `ContextTooLargeError` connect `Error Types & Exceptions` to `Contracts & Validation`, `Compiler Tests`, `Compiler Module`?**
  _High betweenness centrality (0.057) - this node is a cross-community bridge._
- **Why does `compiler.py - Context compiler, token budgeting, emit formats` connect `Audit & CLI Commands` to `Compiler Tests`?**
  _High betweenness centrality (0.046) - this node is a cross-community bridge._
- **Are the 13 inferred relationships involving `SessionManager` (e.g. with `TestSession` and `CompiledContext`) actually correct?**
  _`SessionManager` has 13 INFERRED edges - model-reasoned connections that need verification._
- **Are the 19 inferred relationships involving `SchemaCtx` (e.g. with `TestEdgeCases` and `TestSchemaCtx`) actually correct?**
  _`SchemaCtx` has 19 INFERRED edges - model-reasoned connections that need verification._
- **Are the 18 inferred relationships involving `SessionContext` (e.g. with `TestEdgeCases` and `TestHistory`) actually correct?**
  _`SessionContext` has 18 INFERRED edges - model-reasoned connections that need verification._
- **Are the 6 inferred relationships involving `SessionManager` (e.g. with `Shell History Reader` and `Drift Detection`) actually correct?**
  _`SessionManager` has 6 INFERRED edges - model-reasoned connections that need verification._