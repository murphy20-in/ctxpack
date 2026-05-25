# ctxpack Codebase and Debian Package PR Audit

Audit date: 2026-05-22  
Scope audited:
- Source tree: `/home/kaarthikeya/ctxpack/codebase`
- Debian package: `/home/kaarthikeya/ctxpack/codebase/debian/ctxpack_0.1.0-3_all.deb`
- Related package artifacts: `/home/kaarthikeya/ctxpack/test/*.deb`, `codebase/debian/*.deb`, `codebase/dist/*`

## PR Readiness Verdict

Not PR ready.

The project has a working test subset, but it is not mergeable as a strict PR because the core session lifecycle is not reliable, packaging dependency policy is inconsistent, lint fails, large generated artifacts are present in the tree, the `.deb` uses maintainer-script pip installs, and several public CLI/package claims are not covered by tests.

## Gate Results

Commands run from `/home/kaarthikeya/ctxpack/codebase`:

| Gate | Result | Notes |
|---|---:|---|
| `.venv/bin/pytest tests -q` | Pass | 62 passed |
| `.venv/bin/mypy ctxpack --strict` | Pass | 19 source files checked |
| `.venv/bin/ruff check ctxpack` | Fail | 19 source lint errors |
| `.venv/bin/ruff check ctxpack tests` | Fail | 26 source/test lint errors |
| `.venv/bin/pytest tests -q --cov=ctxpack --cov-report=term-missing` | Pass, weak coverage | 55 percent total coverage |
| `dpkg-deb --info debian/ctxpack_0.1.0-3_all.deb` | Pass | Package is readable by `dpkg-deb` |
| Extracted `.deb` import smoke | Pass on this machine | It imports only because this machine already has all runtime modules |
| `lintian` | Not run | `lintian` is not installed in this environment |

Coverage gaps from the coverage run:

| Module | Coverage |
|---|---:|
| `ctxpack/cli.py` | 0 percent |
| `ctxpack/installer.py` | 0 percent |
| `ctxpack/mcp_server.py` | 13 percent |
| `ctxpack/verifier.py` | 20 percent |
| `ctxpack/watcher.py` | 67 percent |
| Total | 55 percent |

## Blockers

### B-1. Core session lifecycle cannot work as documented

Files:
- `ctxpack/session.py:111`
- `ctxpack/session.py:114`
- `ctxpack/session.py:119`
- `ctxpack/session.py:262`
- `ctxpack/cli.py:50`

Problem:
- The bare `ctxpack` command calls `SessionManager.start()`.
- `start()` writes `.ctx/.session_start`, starts a daemon watcher, registers an `atexit` cleanup, then returns.
- The CLI process exits immediately after returning from `main()`.
- The `atexit` cleanup stops the watcher and removes `.session_start`, `.saving`, and `.commit_hook`.

Impact:
- The documented flow "ctxpack -> work normally -> ctxpack save" does not have a durable session start marker.
- The watcher is not alive after the command exits.
- `ctxpack save` cannot reliably know what changed during the session.
- Automatic idle, commit, and explicit-save detection cannot work from the normal one-shot CLI path.

System-level fix:
- Split the product into two explicit modes:
  - `ctxpack`: stateless context compile/inject plus durable session-start marker. It must not start a daemon watcher that dies with the process.
  - `ctxpack watch`: the only long-running watcher mode. It owns watcher lifecycle and cleanup.
- Move cleanup of `.session_start` to successful save/skip completion only.
- Add CLI integration tests that run `ctxpack --quiet`, exit the process, and assert `.ctx/.session_start` still exists until `ctxpack save`.

### B-2. Debian dependency policy is internally contradictory

Files:
- `pyproject.toml:14`
- `pyproject.toml:17`
- `pyproject.toml:18`
- `pyproject.toml:19`
- `pyproject.toml:20`
- `debian/control:7`
- `debian/control:11`
- `debian/control:13`
- `debian/postinst:8`
- `debian/postinst:15`
- `ctxpack/contracts/models.py:5`

Problem:
- `pyproject.toml` declares `pydantic`, `tiktoken`, `watchdog`, and `rich` as runtime dependencies.
- Debian control makes `pydantic` and `tiktoken` only `Suggests`.
- `ctxpack.contracts.models` imports `pydantic` at module import time, so `pydantic` is not optional.
- `postinst` tries to install missing Python modules with `pip3` during package configuration and ignores failures with `|| true`.

Impact:
- `dpkg` can report the package as installed even if `ctxpack` will not import.
- Package installation depends on network/PyPI behavior during `postinst`.
- Root/user pip installs from a maintainer script are not a PR-ready Debian packaging strategy.
- The `.deb` metadata and Python metadata disagree about what is required.

System-level fix:
- Choose one packaging model and enforce it:
  - Debian-native: declare all required import-time modules in `Depends`, remove all pip calls from `postinst`, and make optional extras truly lazy.
  - Self-contained app: install a managed venv under `/opt/ctxpack`, point `/usr/bin/ctxpack` to that interpreter, and do not install into system `dist-packages`.
- If `pydantic` remains in contracts, it must be a hard dependency.
- Add a `.deb` smoke test that extracts the package into a clean environment without PyPI access and runs `ctxpack --help`, `ctxpack init`, and `ctxpack compile`.

### B-3. Python version requirements are inconsistent

Files:
- `pyproject.toml:10`
- `debian/control:7`
- `debian/changelog:9`
- `ctxpack/init.py:3`
- `ctxpack/session.py:6`
- `ctxpack/audit.py:3`

Problem:
- `pyproject.toml` and the wheel metadata require Python `>=3.11`.
- Debian control says `python3 (>= 3.10)`.
- The code imports `datetime.UTC`, which is Python 3.11+.
- `debian/changelog` claims the Python requirement was relaxed to `>=3.10`, but the code and wheel metadata were not changed.

Impact:
- The `.deb` can install on Python 3.10 systems and fail at runtime.
- The docs, Debian control, and Python metadata cannot all be true.

System-level fix:
- Keep Python `>=3.11` everywhere unless the code is actually ported to 3.10.
- If 3.10 support is required, replace `datetime.UTC` with `datetime.timezone.utc` and run CI on Python 3.10.

### B-4. Lint fails in the exact PR checklist surface

Files:
- `pyproject.toml:37`
- `.github/PULL_REQUEST_TEMPLATE.md`
- `CONTRIBUTING.md`
- `FINAL_AUDIT.md:6`

Evidence:
- `ruff check ctxpack` fails with 19 errors.
- `ruff check ctxpack tests` fails with 26 errors.
- Failures include `F841` unused variables in `mcp_server.py`, `SIM115` in `history.py`, import sorting in `init.py`, and many `E501` line-length violations.

Impact:
- The repo's own PR template requires `ruff check ctxpack/ tests/`.
- `FINAL_AUDIT.md` says lint passes, but it does not.

System-level fix:
- Move Ruff settings to `[tool.ruff.lint]` to remove the deprecation warning.
- Fix all source and test lint issues.
- Add CI coverage for the same command in the PR template.
- Do not keep a "final audit" document that can go stale; generate status from CI or remove it.

### B-5. Public CLI behavior is not tested, and one public command is visibly broken

Files:
- `ctxpack/cli.py:240`
- `ctxpack/cli.py:252`
- `ctxpack/cli.py:255`
- `ctxpack/cli.py:257`

Problem:
- `ctxpack history` builds a Rich table, loops over entries, but `table.add_row(...)` is outside the loop.
- Only the last history entry is printed.
- `ctxpack/cli.py` has 0 percent test coverage.

Impact:
- A documented command gives incorrect output.
- Similar CLI regressions can ship undetected because no `click.testing.CliRunner` tests exist.

System-level fix:
- Fix the indentation so `table.add_row` is inside the loop.
- Add CLI tests for `init`, bare `ctxpack`, `compile`, `note`, `save`, `history`, `restore`, `audit`, and all error paths.

### B-6. The "rich is optional" fallback is broken

Files:
- `debian/control:11`
- `debian/changelog:6`
- `ctxpack/cli.py:24`
- `ctxpack/cli.py:33`
- `ctxpack/cli.py:184`
- `ctxpack/cli.py:252`
- `ctxpack/verifier.py:23`
- `ctxpack/verifier.py:41`
- `ctxpack/verifier.py:94`

Problem:
- `rich` is classified as `Recommends`, and the changelog claims graceful fallback.
- In `cli.py`, `Table = object`, then `Table(title=...)` is called by `audit` and `history`.
- In `verifier.py`, `Text = str`, then `Text(..., style=color)` is called.

Impact:
- Several commands fail when `rich` is absent.
- The `.deb` dependency policy depends on fallback behavior that does not exist.

System-level fix:
- Either make `rich` a hard dependency or implement real fallback table/panel/text helpers.
- Add tests that monkeypatch imports to simulate missing `rich`.

### B-7. MCP server implementation is not PR-ready

Files:
- `ctxpack/mcp_server.py:18`
- `ctxpack/mcp_server.py:48`
- `ctxpack/mcp_server.py:93`
- `ctxpack/mcp_server.py:97`
- `ctxpack/mcp_server.py:99`
- `ctxpack/mcp_server.py:100`
- `ctxpack/mcp_server.py:126`
- `tests/test_mcp.py:6`

Problem:
- The server exposes custom HTTP endpoints, not a real MCP protocol transport.
- `_handle_save_session` finds `repo`, then ignores it.
- It creates a fresh `SessionManager()` and calls `mgr.save()` without loading repo state.
- `SessionManager.save()` returns `ok=True` even when `_repo_path`, `_schema`, and `_config` are unset, so this endpoint can report success while saving nothing.
- `MCPServer.stop()` cannot stop the server because `self._server` is never assigned.
- Tests only check default ports.

Impact:
- A marketed feature can silently do nothing.
- The current tests give a false sense of coverage.

System-level fix:
- Decide whether this is real MCP or a small HTTP helper. Rename it if it is not MCP.
- Pass repo path into `SessionManager.load(repo)` before save.
- Assign `self._server = server`.
- Add endpoint tests using a temporary repo and real HTTP requests.

### B-8. Repository contains generated artifacts and a full virtualenv

Evidence:
- `.venv`: 133M
- `.mypy_cache`: 8.0M
- `dist/ctxpack-0.1.0-py3-none-any.whl`
- `ctxpack.egg-info`
- `build/`
- `.coverage`
- `.pytest_cache`
- `.ruff_cache`
- `ctxpack/__pycache__`
- `tests/__pycache__`
- `debian/ctxpack` staging tree
- `debian/*.deb`
- `/home/kaarthikeya/ctxpack/test/*.deb`

Problem:
- These are build/test outputs, not source.
- There is no root `.gitignore` in `codebase/` to prevent them from being committed.

Impact:
- PR diff will be noisy and large.
- Reviewers cannot distinguish source changes from generated output.
- Build reproducibility is weakened.

System-level fix:
- Add a root `.gitignore`.
- Remove generated artifacts from the PR.
- Keep source, tests, packaging metadata, and documentation only.
- Publish `.deb` and wheels as release artifacts, not source-tree files.

### B-9. Debian build/install scripts are not clean or reproducible

Files:
- `build-deb.sh:21`
- `build-deb.sh:25`
- `build-deb.sh:26`
- `install.sh:4`
- `install.sh:17`
- `install.sh:21`
- `debian/rules:5`
- `debian/install`

Problem:
- `build-deb.sh` requires an existing `.venv`.
- The build uses `--no-isolation`, so it depends on whatever is already installed in that venv.
- `install.sh` hardcodes `ctxpack_0.1.0-1_all.deb`, but the current package is `0.1.0-3` and lives under `debian/`.
- `install.sh` ignores `dpkg -i` failure and then runs `apt-get --fix-broken`.
- `debian/rules` and `debian/install` exist but the build path uses manual `dpkg-deb`, not a normal `dh` build.
- `debian/rules` disables tests with `override_dh_auto_test: true`.

Impact:
- A clean checkout cannot reliably reproduce the package.
- The install helper can report misleading results.
- Debian packaging files give the impression of a debhelper build while the real build bypasses them.

System-level fix:
- Use one build path:
  - Prefer `pybuild`/`debhelper` with `dh_python3`, or
  - Keep a custom `dpkg-deb` builder but remove misleading unused debhelper files.
- Bootstrap or document the build env, do not depend on a checked-in `.venv`.
- Make package build and install smoke tests part of CI.

### B-10. History storage can overwrite data

Files:
- `ctxpack/contracts/constants.py:14`
- `ctxpack/history.py:28`
- `ctxpack/history.py:44`

Problem:
- History filenames use minute-level precision: `%Y-%m-%d_%H%M`.
- Multiple saves in the same minute write the same path.
- `shutil.move` overwrites the previous snapshot.

Impact:
- A user can lose history snapshots with normal repeated saves.

System-level fix:
- Include seconds or a monotonic collision suffix in snapshot filenames.
- Add a test that saves twice in the same minute and asserts two files exist.

## High Priority Findings

### H-1. `ctxpack audit` and drift detection ignore the current saved session

Files:
- `ctxpack/session.py:154`
- `ctxpack/session.py:156`
- `ctxpack/audit.py:20`
- `ctxpack/audit.py:48`

Problem:
- `SessionManager.start()` loads the saved session, but `_detect_drift()` calls `audit(self._schema, None, ...)`.
- `audit()` checks stale files only from `session_ctx.active_files`.
- Passing `None` means stale active files from `session.yaml` are never checked in start drift detection.

Fix:
- Pass the loaded session into audit.
- Add a test where `session.yaml` references a missing file and `start()` reports a stale-file warning.

### H-2. Most persistence writes are not atomic despite audit claims

Files:
- `FINAL_AUDIT.md:11`
- `ctxpack/session.py:112`
- `ctxpack/session.py:167`
- `ctxpack/session.py:174`
- `ctxpack/session.py:260`
- `ctxpack/cli.py:210`
- `ctxpack/cli.py:232`
- `ctxpack/init.py:87`
- `ctxpack/init.py:100`
- `ctxpack/init.py:114`

Problem:
- `FINAL_AUDIT.md` claims all writes are atomic.
- Only history save uses a temp file plus fsync.
- Current session, injected context, notes, scaffolding, and restore writes are plain `write_text()` or append operations.

Fix:
- Add a shared `atomic_write_text(path, text, mode=0o644)` helper.
- Use it for `session.yaml`, config/schema scaffolding, injected context, restore, and any state marker that must survive crashes.

### H-3. Pinned history cannot be restored

Files:
- `ctxpack/history.py:74`
- `ctxpack/history.py:78`
- `ctxpack/history.py:111`

Problem:
- `pin()` renames `2025-05-19_1430.yaml` to `2025-05-19_1430.yaml.PINNED`.
- `restore()` searches only exact `.yaml` or glob `*.yaml`.
- A pinned snapshot is therefore not restorable by date through the existing restore path.

Fix:
- Teach `restore()` to search both `.yaml` and `.yaml.PINNED`.
- Add restore tests for pinned entries.

### H-4. Schema active files, schema notes, and schema known issues are inconsistently compiled

Files:
- `ctxpack/contracts/models.py:27`
- `ctxpack/compiler.py:83`
- `ctxpack/compiler.py:90`
- `ctxpack/compiler.py:97`
- `ctxpack/cli.py:103`

Problem:
- `SchemaCtx.active_context.files`, `SchemaCtx.known_issues`, and `SchemaCtx.notes` exist.
- The compiler only reads known issues, active files, and notes from `SessionContext`.
- `ctxpack compile` creates a `SessionContext(notes=notes)` and ignores schema active files/known issues.

Impact:
- Data users put in `schema.ctx.yaml` may not appear in emitted context.

Fix:
- Define precedence rules: session overrides schema, schema fills defaults.
- Add compiler tests for schema-only active files, known issues, and notes.

### H-5. `.ctxignore` matching is too shallow

Files:
- `ctxpack/init.py:119`
- `ctxpack/extractor.py:227`
- `ctxpack/extractor.py:239`

Problem:
- Default `.ctxignore` includes directory patterns like `.venv/` and `node_modules/`.
- `_apply_ctxignore()` uses `fnmatch.fnmatch(f, pattern)` directly.
- Patterns ending in `/` will not ignore nested paths like `node_modules/pkg/file.js`.

Fix:
- Implement gitignore-style directory semantics, or use a small ignore parser.
- Add tests for nested ignored files.

### H-6. Shell history collection is unreliable and privacy-sensitive

Files:
- `ctxpack/extractor.py:147`
- `ctxpack/extractor.py:160`
- `ctxpack/extractor.py:176`

Problem:
- The extractor reads global shell history files.
- Most shell history formats do not include the repo path, so the repo filter often drops relevant commands.
- Secret filtering is partial.
- This feature is not opt-in.

Fix:
- Make shell history capture disabled by default or explicitly opt-in.
- Prefer a project-local command log written by ctxpack shell integration.
- Expand redaction and add tests for secrets.

### H-7. Package file permissions are not fully normalized

Evidence from `dpkg-deb --contents debian/ctxpack_0.1.0-3_all.deb | rg "rw-rw"`:

```text
./usr/lib/python3/dist-packages/ctxpack-0.1.0.dist-info/RECORD
./usr/lib/python3/dist-packages/ctxpack-0.1.0.dist-info/WHEEL
./usr/lib/python3/dist-packages/ctxpack-0.1.0.dist-info/licenses/LICENSE
./usr/share/doc/ctxpack/LICENSE.gz
./usr/share/doc/ctxpack/README.md.gz
./usr/share/doc/ctxpack/changelog.gz
```

Problem:
- Several installed package files are `664`, group-writable.
- The build script normalizes only selected extensions and misses `.gz`, `RECORD`, `WHEEL`, and dist-info license files.

Fix:
- After staging, run a general permission pass:
  - directories: `755`
  - regular files: `644`
  - executables under `/usr/bin`: `755`
  - maintainer scripts: `755`

### H-8. Debian changelog is invalid/incomplete for normal Debian tooling

Files:
- `debian/changelog:1`
- `debian/changelog:14`
- `debian/changelog:38`

Problem:
- The top `0.1.0-3` changelog entry has no maintainer/date trailer.
- The older trailers say `Wed, 22 May 2026`; the current date is Friday, 2026-05-22.
- This file is installed into package docs, but is not valid enough for a normal Debian source build.

Fix:
- Add a valid trailer for every changelog entry.
- Generate entries with `dch` or validate with Debian tooling.

### H-9. Tests pass locally but do not test installed artifacts

Files:
- `.github/workflows/ci.yml`
- `tests/test_mcp.py`
- `tests/test_verifier.py`

Problem:
- CI runs only editable/source tests.
- There is no wheel install smoke test.
- There is no `.deb` extract/install smoke test.
- `tests/test_verifier.py` imports `rich` directly, so tests cannot validate no-rich fallback.
- `tests/test_compiler_edge_cases.py` asserts a tiktoken-specific count, contradicting the optional-tiktoken Debian strategy.

Fix:
- Add matrix jobs:
  - source tests
  - built wheel tests
  - no optional dependencies tests
  - `.deb` extract smoke
  - lintian if available

### H-10. `install_shell` can edit user profiles destructively

Files:
- `ctxpack/installer.py:53`
- `ctxpack/installer.py:60`
- `ctxpack/installer.py:79`
- `ctxpack/installer.py:80`

Problem:
- Installer appends directly to shell rc files with no backup.
- Uninstall removes every line containing `ctxpack`, including unrelated user comments or commands.
- The shipped shell scripts are mostly ignored for bash/zsh/fish; the installer writes its own alias instead.

Fix:
- Manage a marked block with begin/end sentinels.
- Create a backup before modifying profile files.
- Remove only the managed block.
- Add tests with temporary rc files.

## Medium Priority Findings

### M-1. Build metadata is incomplete for publication

Files:
- `pyproject.toml`
- `debian/copyright`

Problem:
- `pyproject.toml` has no authors, classifiers, project URLs, or console script docs.
- `debian/copyright` contains only `Format`, `Upstream-Name`, and `License`; it lacks `Files`, `Copyright`, and license text.

Fix:
- Complete Python project metadata.
- Complete Debian copyright metadata.

### M-2. `mypy` strictness is bypassed for watcher

File:
- `ctxpack/watcher.py:1`

Problem:
- The file starts with `# mypy: ignore-errors`.
- This hides typing errors in a concurrency-heavy module.

Fix:
- Remove the module-level ignore.
- Use targeted type aliases/protocols for optional watchdog imports.

### M-3. `verify_timeout_seconds` config is ignored

Files:
- `ctxpack/contracts/models.py:105`
- `ctxpack/verifier.py:130`

Problem:
- Config has `verify_timeout_seconds`.
- The verifier hardcodes `timeout = 300`.

Fix:
- Pass config session timeout into `_get_user_input()`.
- Add tests for timeout configuration.

### M-4. Error handling falls back to broad `except Exception`

Files:
- `ctxpack/extractor.py:100`
- `ctxpack/history.py:45`
- `ctxpack/session.py:252`
- `ctxpack/mcp_server.py:59`
- `ctxpack/mcp_server.py:74`
- `ctxpack/mcp_server.py:90`
- `ctxpack/mcp_server.py:102`

Problem:
- Broad exceptions hide operational failures and make debugging hard.

Fix:
- Catch expected exceptions.
- Return structured errors in result objects.
- Log or surface unexpected exceptions.

### M-5. Package claims and docs are stale

Files:
- `README.md`
- `FINAL_AUDIT.md`
- `doc/doc/steps.md`
- `debian/changelog`

Problem:
- Docs claim a complete package and passing lint.
- `steps.md` says optional libraries degrade gracefully, but pydantic and rich paths are not truly optional.

Fix:
- Treat docs as part of release validation.
- Add a docs consistency checklist to CI or PR review.

### M-6. `build-deb.sh` contains generated file writes and destructive cleanup

Files:
- `build-deb.sh:21`
- `build-deb.sh:42`

Problem:
- The script deletes staging and `dist`.
- It generates the CLI wrapper with an inline heredoc.

Fix:
- Keep the wrapper as a tracked template or use setuptools entry points through Debian tooling.
- Make cleanup explicit in build docs and keep build artifacts outside source.

## Low Priority Findings

### L-1. Ruff configuration uses deprecated top-level keys

File:
- `pyproject.toml:37`

Fix:
- Move `select` to `[tool.ruff.lint]`.

### L-2. `prerm` message has stale version

File:
- `debian/prerm`

Problem:
- It prints `Removing ctxpack v0.1.0-2...` while the package is `0.1.0-3`.

Fix:
- Keep version output generated or remove version-specific text.

### L-3. Package docs include compressed README/LICENSE with group-writable modes

Same root cause as H-7. Normalize permissions after compression.

### L-4. Repo is not currently a git repository

Observation:
- Running `git status` from `/home/kaarthikeya/ctxpack` and `/home/kaarthikeya/ctxpack/codebase` returned "not a git repository".

Impact:
- I could not distinguish tracked files from local generated output using git.
- Before PR, initialize/use the actual repo and verify the diff contains only source changes.

## System-Level Fix Plan

### Phase 1. Clean the source tree

Actions:
- Add a root `.gitignore`.
- Remove `.venv`, caches, `.coverage`, `build`, `dist`, `ctxpack.egg-info`, `__pycache__`, staged `debian/ctxpack`, and checked-in `.deb` files.
- Keep package artifacts in CI/release outputs only.

Acceptance gates:

```bash
find . -name '__pycache__' -o -name '*.pyc' -o -name '.coverage'
find . -maxdepth 3 -type d \( -name '.venv' -o -name '.mypy_cache' -o -name '.pytest_cache' -o -name '.ruff_cache' -o -name 'dist' -o -name 'build' \)
```

Both should return no source-tree artifacts intended for PR.

### Phase 2. Fix dependency and Python-version policy

Actions:
- Set Python requirement consistently to `>=3.11`, or genuinely port/test to 3.10.
- Remove pip installs from `debian/postinst`.
- Make `pydantic` hard dependency or remove import-time pydantic usage.
- Decide whether `rich`, `watchdog`, and `tiktoken` are hard deps or true optional deps.

Acceptance gates:

```bash
python3.11 -m pytest tests -q
python3.12 -m pytest tests -q
python3.11 -m pip install dist/*.whl
ctxpack --help
```

Add no-optional-dependency tests if any dependency remains optional.

### Phase 3. Repair session lifecycle

Actions:
- Make bare `ctxpack` persist session start without starting an in-process daemon watcher.
- Make `ctxpack watch` the explicit foreground watcher.
- Make `ctxpack save` load repo state, extract since durable session start, save atomically, then clean markers.
- Make cleanup idempotent and tied to lifecycle completion, not process exit.

Acceptance gates:

```bash
ctxpack init
ctxpack --quiet
test -f .ctx/.session_start
ctxpack note "audit smoke"
ctxpack save
test -f .ctx/session.yaml
test ! -f .ctx/.session_start
```

### Phase 4. Expand test coverage around public behavior

Actions:
- Add `click.testing.CliRunner` tests for every command.
- Add MCP/HTTP endpoint tests or remove/rename MCP claim.
- Add package smoke tests for wheel and `.deb`.
- Add no-rich/no-watchdog/no-tiktoken simulations if optional behavior is kept.
- Add history collision and pinned restore tests.

Target:
- Keep total coverage above 80 percent.
- Require nonzero coverage for `cli.py`, `installer.py`, `mcp_server.py`, and `verifier.py`.

### Phase 5. Normalize Debian packaging

Actions:
- Use `dh`/`pybuild` or a single custom `dpkg-deb` path, not both.
- Validate changelog and copyright.
- Normalize permissions for every staged file.
- Remove maintainer-script network behavior.
- Add package inspection in CI.

Acceptance gates:

```bash
dpkg-deb --info debian/ctxpack_*.deb
dpkg-deb --contents debian/ctxpack_*.deb
dpkg-deb --contents debian/ctxpack_*.deb | rg 'rw-rw' && exit 1 || true
```

Run `lintian` in CI where available.

### Phase 6. Make persistence safe

Actions:
- Add a shared atomic write helper.
- Use collision-safe history names.
- Treat shell history capture as opt-in.
- Implement real ignore semantics.

Acceptance gates:
- Crash-safe session write tests.
- Double-save-in-same-minute tests.
- Pinned restore tests.
- Ignore-pattern tests for nested directories.

## PR Ready Checklist

The PR should not be marked ready until all of these are true:

- `ruff check ctxpack tests` passes.
- `mypy ctxpack --strict` passes without file-level `ignore-errors`.
- `pytest tests -q --cov=ctxpack --cov-report=term-missing` passes with meaningful CLI/package coverage.
- Bare `ctxpack` lifecycle smoke works across separate processes.
- `.deb` has no pip/network behavior in maintainer scripts.
- Debian and Python dependency metadata agree.
- Python version metadata agrees with code and CI.
- `.deb` contents have root ownership and normalized permissions.
- No generated artifacts or virtualenv are present in the PR.
- Documentation and changelog reflect the actual tested behavior.

## Strict Merge Recommendation

Do not merge this as-is.

The highest-value path is not to patch one issue at a time. First stabilize the system contract:

1. Decide packaging model and dependency policy.
2. Fix the session lifecycle so the core product works across separate CLI invocations.
3. Add black-box CLI/package tests around the actual user flow.
4. Clean generated artifacts from the PR.
5. Then fix lint and smaller correctness issues.

After those are done, the remaining work is ordinary hardening rather than architecture repair.
