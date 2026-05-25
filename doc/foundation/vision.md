# ctxpack — Project Vision

## Mission

Eliminate context loss in LLM-assisted development. Every session starts with perfect knowledge of what came before.

## The Problem

LLM-assisted development has a fundamental memory problem: every new chat starts from zero. Developers constantly re-explain:

- What project they're working on
- What language and framework they're using
- What conventions the project follows
- What they were working on last session
- What issues they were debugging
- What files they were editing
- What constraints the model must follow

This re-explanation is not just tedious — it's error-prone. Context gets lost, conventions get violated, and architectural decisions get reversed because the new session doesn't know what the old session decided.

## The Solution

ctxpack makes project context **persistent, portable, and deterministic**:

- **Persistent**: Context survives terminal closes, computer restarts, and team handoffs
- **Portable**: Context is relative to the repo, not the machine — share via git
- **Deterministic**: Same repo + same schema = same context block, every time

## Core Loop

```
1. /ctxpack in empty repo → scaffold .ctx/ structure
2. /ctxpack in existing repo → inject saved context into LLM
3. Work with the LLM as normal
4. Session ends (idle/close/explicit) → context extracted and saved
5. Next /ctxpack → context restored from last session
```

## Design Values

1. **Determinism over cleverness.** ctxpack's outputs are reproducible. No randomness, no heuristics, no guesswork.

2. **Minimum viable context.** Only what's needed, nothing more. Token budgets are hard limits enforced at compile time.

3. **Human in control.** The schema is human-authored. The verifier requires human confirmation. ctxpack suggests — it never overrides.

4. **Works everywhere.** bash, zsh, fish, PowerShell. macOS, Linux, Windows. Claude Code, any LLM with system prompts.

5. **Unobtrusive.** No background servers (except optional MCP). No telemetry. No lock-in. Uninstall by deleting .ctx/ and the alias.

## Long-Term Vision

### v0.1 — Session Context Manager (current)
- `/ctxpack init` scaffolds an empty repo
- `/ctxpack` restores context at session start
- `/ctxpack save` extracts and persists context at session end
- Token budget enforcement with tiktoken
- Rich TUI verify prompt
- Session history with pinning and pruning
- MCP server for IDE integration

### v0.2 — Team and IDE Integration
- VSCode extension (auto-detect .ctx/, show context panel)
- JetBrains plugin
- GitHub Action for CI context validation
- Team-shared schema templates

### v0.3 — Cross-Project and Workflow
- Multi-project context aggregation
- Workflow templates (web-dev, ML, embedded)
- Schema linting and validation CLI
- Context diff visualization

### v1.0 — Mature Ecosystem
- Plugin system for custom extractors and emitters
- Context graph visualization
- Automated schema suggestion from repo analysis
- First-class Claude Code integration via MCP

## Non-Goals

ctxpack will never be:
- A build system
- A package manager
- A CI/CD platform
- An IDE
- A knowledge base (it stores context, not documents)
- A telemetry or analytics platform
- A replacement for git

## Success Metrics

| Metric | Target |
|--------|--------|
| Time saved per session | > 2 minutes (vs. manual context re-entry) |
| Schema adoption rate | > 80% of team members |
| Context continuity | > 95% of sessions have accurate restored context |
| Token budget compliance | 100% (hard limit enforced) |
| Cross-platform compatibility | All 4 shells, all 3 OS platforms |
| Test coverage | > 85% on core modules |
