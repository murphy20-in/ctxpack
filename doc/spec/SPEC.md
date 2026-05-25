# ctxpack — System Specification

## Problem
LLM-assisted development sessions suffer from context loss: every new chat starts from zero. Developers re-explain project identity, conventions, current tasks, known issues, and constraints in every session. This is repetitive, error-prone, and limits the effectiveness of LLM coding assistants.

## Target Users
- Individual developers using Claude Code, ChatGPT, or any LLM coding assistant
- Teams sharing project context across multiple developers
- CI/CD pipelines that need deterministic context injection

## User Journey
1. Developer starts work in a repo → types `/ctxpack`
2. ctxpack detects `.ctx/` directory → loads schema + session state
3. ctxpack compiles token-budgeted context → injects into LLM system prompt
4. Developer works with LLM, making changes, running commands
5. Session ends (idle/SIGHUP/explicit) → ctxpack extracts changes
6. Extracted context presented for verification → developer confirms/edits
7. Confirmed context saved → available for next session

## Core Loop (Deterministic)
```
  /ctxpack init     → scaffold .ctx/ in empty repo
  /ctxpack          → restore context at session start
  [work session]    → watcher monitors for session end
  [trigger]         → idle / SIGHUP / explicit / commit hook
  extract           → git diff, @ctx: parsing, shell history, notes
  compile           → token budget enforcement + priority eviction
  verify            → rich TUI diff display + user confirmation
  save              → atomic write to session.yaml + history archive
```

## Non-Goals
- ctxpack is NOT a build system
- ctxpack is NOT a package manager
- ctxpack is NOT a CI/CD platform
- ctxpack is NOT an IDE
- ctxpack is NOT a general knowledge base
- ctxpack does NOT replace git
- ctxpack does NOT send telemetry
- ctxpack does NOT require network access

## Supported Platforms
| Platform | Support Level | Notes |
|----------|--------------|-------|
| Linux (x86_64, aarch64) | Full | Primary target. All shells supported. |
| macOS (Intel, Apple Silicon) | Full | SIGHUP detection, file watching. |
| Windows (10+, 11) | Full | PowerShell and Git Bash support. No SIGHUP. File watching via watchdog. |

## Runtime Constraints
| Constraint | Specification |
|------------|--------------|
| Python version | 3.11+ |
| Session start latency | < 2 seconds from command to context injected |
| Memory footprint | < 50MB peak during extraction |
| Compilation time | < 500ms for context compilation |
| Git operations | 5-second timeout — skip gracefully if exceeded |
| Watcher CPU usage | < 1% idle (watchdog-based file monitoring) |

## Performance Constraints
| Metric | Target | Hard Limit |
|--------|--------|------------|
| Token budget (reserved) | 800 tokens | 900 tokens (hard_limit) |
| Token budget (warn) | 700 tokens | — |
| Digest size | 200 tokens | — |
| History retention | 30 days | Configurable |
| Idle timeout | 30 minutes | Configurable |
| Verify timeout | 300 seconds | Configurable |

## Security Constraints
- No credentials, API keys, or secrets stored in any .ctx/ file
- No network communication (MCP server is optional and opt-in)
- All file writes use atomic write pattern (tmp + rename)
- Shell history is read-only — never modified
- Only read-only git operations (git diff, git log)
- No execution of arbitrary user files

## Portability Requirements
- All persisted paths must be relative to repo root
- No hardcoded paths in any configuration
- Cross-platform path handling via pathlib exclusively
- Shell dispatch for bash, zsh, fish, PowerShell
- Line ending awareness (LF for shell scripts, OS-native for config)

## Deterministic Guarantees
| Guarantee | Mechanism | Enforcement |
|-----------|-----------|-------------|
| Token counts reproducible | tiktoken cl100k_base encoding | Runtime check |
| Compiler output deterministic | Pure function, no I/O | Architecture rule |
| Priority eviction ordered | Numeric priority field, stable sort | Test coverage |
| Session save atomic | tmp file + fsync + rename | Invariant check |
| History archive deterministic | Timestamp-based naming | Format rule |
| Digest format consistent | Template with required fields | Phase output rule |
