# ctxpack — System Invariants

## Persistence Invariants
1. `session.yaml` MUST NEVER be committed to git (listed in .gitignore)
2. `schema.ctx.yaml` MUST ALWAYS be committed to git (NOT in .gitignore)
3. No absolute paths MAY be persisted in any .ctx/ file
4. All file writes MUST be atomic (write to .tmp → fsync → rename)
5. The last history snapshot MUST NEVER be pruned, regardless of age

## Determinism Invariants
6. The compiler MUST produce identical output for identical inputs
7. Token counts MUST be reproducible across runs and platforms
8. Section priority eviction MUST use stable ordering (priority, then insertion order)
9. All emitted formats MUST include a token count footer
10. The compiler MUST NOT perform any I/O (pure function)

## Behavioral Invariants
11. The watcher MUST run as a daemon thread
12. The watcher MUST NOT block the main process on any trigger
13. Git operations MUST timeout after 5 seconds
14. Shell history reading MUST be best-effort (silent skip on failure)
15. Non-TTY sessions MUST auto-confirm verify without interactive prompt
16. Context output MUST NEVER exceed the hard_limit (900 tokens)

## Architecture Invariants
17. compiler.py MUST NOT import watcher.py, verifier.py, or mcp_server.py
18. watcher.py MUST NOT import compiler.py or verifier.py
19. All pydantic models MUST use Pydantic v2 (BaseModel, model_validator, field_validator)
20. All file paths MUST use pathlib.Path
21. No module MAY have circular dependencies
22. The MCP server MUST be optional (graceful degradation if httpx missing)

## Invariant Enforcement

| Invariant | Enforced By | Phase | Violation Response |
|-----------|-------------|-------|-------------------|
| 1-2 | .gitignore + code review | Phase 10 | Update .gitignore |
| 3 | Static analysis | Phase 5 | Flag in VALIDATION_REPORT |
| 4 | Implementation pattern | Phase 4+ | Rewrite to atomic pattern |
| 5 | HistoryManager | Phase 8 | Fix pruning logic |
| 6 | Compiler purity | Phase 4 | Remove I/O from compiler |
| 7 | tiktoken cl100k_base | Phase 4 | Verify encoding selection |
| 8 | Compiler algorithm | Phase 4 | Fix sort to be stable |
| 9 | Emit functions | Phase 4 | Add token count footer |
| 10 | Architecture rule | Phase 4 | Move I/O to extractor |
| 11-12 | Watcher implementation | Phase 8 | Set daemon=True |
| 13 | Git operations | Phase 8 | Add timeout to subprocess |
| 14 | Shell history read | Phase 8 | Wrap in try/except |
| 15 | Verifier | Phase 8 | Check isatty() before prompt |
| 16 | Compiler + budget | Phase 4 | Check in compile() |
| 17-18 | Import analysis | Phase 5 | Check import graph |
| 19 | Code generation | Phase 2 | Use BaseModel, not dataclass |
| 20 | Code generation | Phase 4 | Use pathlib, not os.path |
| 21 | Import cycle analysis | Phase 5 | Verify DAG structure |
| 22 | MCP server | Phase 8 | try/except import |
