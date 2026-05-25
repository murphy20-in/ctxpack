# ctxpack — Project Constraints

## Technical Constraints

### Runtime Constraints
| Constraint | Value | Rationale |
|------------|-------|-----------|
| Python version | 3.11+ | Pydantic v2 requires 3.10+, match-subscript requires 3.11+ |
| Dependencies | Minimal core | click, pyyaml, tiktoken, watchdog, rich; httpx optional for MCP |
| Installation | pip install ctxpack | Single command, no system dependencies |
| Shell support | bash, zsh, fish, PowerShell | All major development shells |
| Platform support | macOS, Linux, Windows | Cross-platform path handling required |
| Terminal requirement | TTY for verify prompt | Falls back to auto-confirm in CI/non-TTY |

### Performance Constraints
| Constraint | Budget | Notes |
|------------|--------|-------|
| Session start | < 2 seconds | From /ctxpack to context injected |
| Repo root detection | < 100ms | Walk up from cwd, max 50 levels |
| Context compilation | < 500ms | Pure computation, no I/O |
| Git operations | 5s timeout | Prevent hang on network repos |
| Watcher CPU usage | < 1% idle | Daemon thread, watchdog-based |
| Memory footprint | < 50MB | Peak during extraction with large repos |

### Token Budget Constraints
| Parameter | Default | Hard Limit | Behavior If Exceeded |
|-----------|---------|------------|----------------------|
| reserved | 800 tokens | 900 tokens | Drop lowest-priority sections |
| warn_at | 700 tokens | — | Yellow warning in audit/verify |
| hard_limit | 900 tokens | — (fixed) | Raise ContextTooLargeError |
| Digest budget | 200 tokens | — | Enforced per phase in build pipeline |

### Security Constraints
| Area | Constraint | Rationale |
|------|------------|-----------|
| Path handling | pathlib.Path only, no os.path | Prevent path traversal, ensure cross-platform |
| File writes | Atomic (tmp + rename) | Prevent partial/corrupt state |
| Secrets | Never stored in .ctx/ | schema.ctx.yaml is committed — no credentials |
| Shell history | Best-effort read, never write | Read-only access to $HISTFILE |
| Git access | Read-only, no push/pull | git diff/log only, no remote operations |
| Network | None (optional MCP server) | Core tool works fully offline |

### Portability Constraints
| Requirement | Implementation |
|-------------|---------------|
| All paths relative | repo root relative, no absolute paths in artifacts |
| No hardcoded paths | Repo root detected by walking up from cwd |
| Path separator neutral | pathlib handles / vs \ transparently |
| Shell history | Multiple formats: bash HISTFILE, zsh, fish |
| Home directory | Never accessed (except shell history) |
| Temp directory | For atomic writes — same filesystem as target |

---

## Design Constraints

### Architecture Constraints
1. **Compiler must be pure.** No filesystem access, no network, no side effects.
2. **Watcher must be a daemon thread.** Never blocks the main process.
3. **Verifier must work in non-TTY mode.** CI pipelines auto-confirm.
4. **MCP server is optional.** Core tool works without it.
5. **No circular dependencies.** Dependency graph is a DAG.
6. **Models are Pydantic v2.** No dataclasses for persisted schemas.

### Data Constraints
7. **session.yaml is never hand-written.** Always produced by the extractor.
8. **schema.ctx.yaml is always human-authored.** Never modified by ctxpack after init.
9. **All timestamps are ISO 8601.** Consistent datetime format everywhere.
10. **All token counts use tiktoken cl100k_base.** Single encoding for reproducibility.

### Behavior Constraints
11. **No telemetry, no analytics, no phone-home.** Fully offline tool.
12. **No global state.** All state is in the repo's .ctx/ directory.
13. **No background processes on install.** Watcher only runs during active sessions.
14. **No automatic git operations on user's behalf.** Only read-only git diff/log.
15. **No silent data loss.** Every file operation is atomic and verified.

---

## Repository Constraints

### File System
| Item | Constraint | Rationale |
|------|------------|-----------|
| .ctx/ location | Always {repo_root}/.ctx/ | No global .ctx/ fallback |
| schema.ctx.yaml | Committed to git | Team shares project identity |
| session.yaml | Gitignored | Contains machine-specific state |
| config.yaml | Committed to git | No secrets in config |
| history/ | Gitignored | Auto-managed snapshots |
| Temp files (dot-prefixed) | Gitignored | .session_start, .session_notes, etc. |

### Build Pipeline (Crescendo Chain)
| Phase | Mode | Constraint |
|-------|------|------------|
| Phase 0 | SPEC | No code, only specifications |
| Phase 1 | CONTRACT | No implementation, only graph |
| Phase 2 | CONTRACT | No logic, only types |
| Phase 3 | TEST | No implementation, only tests |
| Phase 4 | IMPLEMENT | Minimal core only |
| Phase 5 | VALIDATE | No repairs, only catalog |
| Phase 6 | REPAIR | Only validated violations |
| Phase 7 | COMPRESS | Maximum 1500 tokens |
| Phase 8 | IMPLEMENT | One subsystem per phase |
| Phase 9 | IMPLEMENT | Integration only, no rewrites |
| Phase 10 | IMPLEMENT | Docs reflect implementation |
| Phase 11 | AUDIT | No changes, only audit |
| Phase 12 | AUDIT | PR-ready or not, no ambiguity |

---

## Testing Constraints

| Area | Constraint |
|------|------------|
| Real HOME access | Never — tmp_path for all tests |
| Network calls | Never |
| Nondeterministic timestamps | Never — use fake clocks |
| random() | Only if seeded deterministically |
| Test coverage | > 85% on ctxpack/ (excluding mcp_server.py) |
| mypy | Strict mode — no Any, no implicit Optional |
| ruff | Rules: E, F, I, N, UP, B, SIM |
