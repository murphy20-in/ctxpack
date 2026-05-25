# ctxpack v0.1.0 — PR Readiness Audit

**Package audited:** `ctxpack_0.1.0-1_all.deb`
**Docs audited:** `steps.md`
**Total issues found:** 24 (5 blockers · 7 high · 8 medium · 4 low)

---

## Summary

| Severity | Count | Areas |
|----------|-------|-------|
| Blocker | 5 | Correctness, Packaging, Security |
| High | 7 | Correctness, Security, Packaging |
| Medium | 8 | Correctness, UX, Docs, Packaging |
| Low | 4 | Docs, Packaging, UX |

Fix all 5 blockers and the 7 high-priority issues before merging. Medium and low items can be batched in a follow-up pass.

---

## Blockers

### B-1 · `save` command calls `start()` instead of just saving

**File:** `cli.py` — `save` command

**Problem:** The `save` command instantiates a new `SessionManager` and calls `mgr.start()` before `mgr.save()`. `start()` launches a new `SessionWatcher` thread and registers a second `atexit` handler every time someone runs `ctxpack save` — session state is re-initialised from disk, the watcher fires again, and the context injected to stdout pollutes the save output.

**Fix:**

```python
# cli.py — save command should be standalone
@main.command()
def save() -> None:
    repo_root = _find_repo_root(Path.cwd())
    if not repo_root:
        console.print("[red]No .ctx/ directory found.[/red]")
        raise SystemExit(1)
    mgr = SessionManager()
    # Load state without starting watcher
    result = mgr.load(repo_path=repo_root)
    if not result.ok:
        for err in result.errors:
            console.print(f"[red]{err}[/red]")
        return
    save_result = mgr.save()
    if save_result.ok:
        console.print("[green]Session saved.[/green]")
    else:
        for err in save_result.errors:
            console.print(f"[red]{err}[/red]")
```

---

### B-2 · `restore` command is a stub — silently does nothing

**File:** `cli.py` — `restore` command

**Problem:** `cli.py restore()` just prints a yellow warning. `HistoryManager.restore()` is fully implemented. The CLI command is never wired to it. Any user who runs `ctxpack restore <date>` gets a message and no action, with no indication the snapshot was not restored.

**Fix:**

```python
@main.command()
@click.argument("date", required=False, default=None)
def restore(date: str | None) -> None:
    repo_root = _find_repo_root(Path.cwd())
    if not repo_root:
        console.print("[red]No .ctx/ found.[/red]")
        raise SystemExit(1)
    mgr = HistoryManager()
    if not date:
        entries = mgr.list(repo_root)
        if not entries:
            console.print("[yellow]No history entries.[/yellow]")
            return
        date = sorted(entries, key=lambda e: e.date)[-1].date.strftime("%Y-%m-%d_%H%M")
    try:
        session = mgr.restore(repo_root, date)
        (repo_root / ".ctx" / "session.yaml").write_text(
            yaml.dump(session.model_dump(), default_flow_style=False))
        console.print(f"[green]Restored session {date}.[/green]")
    except FileNotFoundError as e:
        console.print(f"[red]{e}[/red]")
        raise SystemExit(1)
```

---

### B-3 · `watch` command is a stub — silently does nothing

**File:** `cli.py` — `watch` command

**Problem:** `cli.py watch()` prints a yellow warning. `SessionWatcher.start()` exists and is functional. The foreground watcher is documented in `steps.md` but never callable. Users who try to run it in a pipeline or CI context have no working path.

**Fix:**

```python
@main.command()
def watch() -> None:
    repo_root = _find_repo_root(Path.cwd())
    if not repo_root:
        console.print("[red]No .ctx/ found.[/red]")
        raise SystemExit(1)
    mgr = SessionManager()
    result = mgr.start(repo_path=repo_root)
    if not result.ok:
        for err in result.errors:
            console.print(f"[red]{err}[/red]")
        raise SystemExit(1)
    console.print("[cyan]Watcher running. Ctrl-C to stop.[/cyan]")
    try:
        import time
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        console.print("[yellow]Watcher stopped.[/yellow]")
```

---

### B-4 · File ownership baked in as `kaarthikeya:kaarthikeya`

**File:** `.deb` package — all paths

**Problem:** Every file and directory in the `.deb` has owner uid/gid set to `kaarthikeya`. On any other machine, `dpkg` will install files with those numeric ids as owner rather than root, which breaks `/usr/bin/ctxpack` being executable by other users and causes sudo-sensitive permission warnings on some Debian derivatives.

**Fix:**

```bash
# In build-deb.sh, before running dpkg-deb:
find debian/ctxpack -exec chown root:root {} \;
find debian/ctxpack -type f -exec chmod 644 {} \;
find debian/ctxpack/usr/bin -exec chmod 755 {} \;

# Or pass the flag directly:
dpkg-deb --root-owner-group --build debian/ctxpack debian/ctxpack_0.1.0-1_all.deb
```

---

### B-5 · `postinst` runs `pip install` as root without a venv

**File:** `DEBIAN/postinst`

**Problem:** The `postinst` script runs `pip3 install --break-system-packages` as root during `dpkg configure`. This overwrites system Python packages globally, can corrupt the system Python on Ubuntu 24.04+ (where PEP 668 is enforced), and is a supply-chain risk — any compromised package on PyPI gets root-installed. Failures are silently swallowed with `|| true`.

**Fix:**

```
# Option A — require system packages in Depends (cleanest):
Depends: python3 (>= 3.11), python3-click, python3-yaml,
         python3-pydantic, python3-rich, python3-watchdog

# Option B — install to a managed venv owned by root:
VENV=/opt/ctxpack/venv
python3 -m venv "$VENV"
"$VENV/bin/pip" install --quiet click pydantic pyyaml rich tiktoken watchdog
# Update /usr/bin/ctxpack shebang to use $VENV/bin/python3

# Option C — move deps from Recommends → Depends and remove postinst pip logic entirely
```

---

## High Priority

### H-1 · `_get_next_session_number` uses date arithmetic, not a counter

**File:** `session.py`

**Problem:** `_get_next_session_number()` computes `max(year*10000 + month*100 + day) + 1`. On a day with multiple saves this returns the same number for every save. It also returns a number like `20260522` for "session 1" rather than `1`. `session_number` is supposed to be a monotonic human-readable counter.

**Fix:**

```python
def _get_next_session_number(self) -> int:
    if not self._repo_path:
        return 1
    entries = self._history.list(self._repo_path)
    if not entries:
        return 1
    nums = []
    for e in entries:
        try:
            data = yaml.safe_load(e.path.read_text())
            nums.append(data.get("session_number", 0))
        except Exception:
            continue
    return max(nums, default=0) + 1
```

---

### H-2 · Verifier `?` help branch confirms without re-prompting

**File:** `verifier.py` — `_get_user_input`

**Problem:** When the user types `?` to see help, the waiter thread calls `event.set()` and returns. `result` remains `None`. The outer code falls through to the default `VerifyResult(confirmed=True)` — the session is silently saved without the user confirming. The help option effectively becomes "confirm without reading".

**Fix:**

```python
elif inp == "?":
    self.console.print("[cyan]c[/cyan]: save and confirm")
    self.console.print("[cyan]e[/cyan]: edit context in editor")
    self.console.print("[cyan]s[/cyan]: skip (don't save)")
    # Re-prompt instead of returning — extract to _handle_choice helper
    inp = input("[c]onfirm [e]dit [s]kip: ").strip().lower()
    # Then handle inp again
```

---

### H-3 · `git diff --since` is not a valid git flag

**File:** `extractor.py` — `GitHelper`

**Problem:** `GitHelper` uses `git diff --since=<date> HEAD` and `git diff --since=<date> HEAD --stat`. The `--since` flag is only valid for `git log`, not `git diff`. These commands silently return empty output, so `changed_files` and `git_summary` are always empty after any session involving git. The fallback then lists all root-level files as "changed".

**Fix:**

```python
def get_changed_files(self, since: datetime | None = None) -> list[str]:
    if since is None:
        return []
    since_str = since.strftime("%Y-%m-%dT%H:%M:%S")
    # Get the commit hash just before session start
    rev = self._run(["rev-list", "-1", f"--before={since_str}", "HEAD"])
    if not rev:
        return []
    output = self._run(["diff", "--name-only", rev, "HEAD"])
    if output:
        return [f.strip() for f in output.split("\n") if f.strip()]
    return []
```

---

### H-4 · `HistoryManager.list()` pinned entry detection is broken

**File:** `history.py`

**Problem:** `PINNED_SUFFIX` is `'.PINNED'`. `list()` checks `if p.suffix not in ('.yaml', PINNED_SUFFIX)`. A pinned file named `2026-05-21_1615.yaml.PINNED` has `p.suffix == '.PINNED'`, which passes the check. But then `p.stem` is `2026-05-21_1615.yaml`, which `strptime` fails to parse. Pinned entries are silently skipped from the history list.

**Fix:**

```python
for p in sorted(history_dir.iterdir()):
    pinned = p.name.endswith(PINNED_SUFFIX)
    if pinned:
        base = p.name[:-len(PINNED_SUFFIX)]   # → 2026-05-21_1615.yaml
        stem = Path(base).stem                  # → 2026-05-21_1615
    elif p.suffix == ".yaml":
        stem = p.stem
    else:
        continue
    try:
        date = datetime.strptime(stem, HISTORY_FILENAME_FORMAT)
        entries.append(HistoryEntry(path=p, date=date, pinned=pinned))
    except ValueError:
        continue
```

---

### H-5 · Shell history leaks commands from unrelated projects and may include secrets

**File:** `extractor.py` — `_read_shell_history`

**Problem:** The method reads `~/.zsh_history` / `~/.bash_history` and filters on repo path as a substring. The exclusion set is tiny; sensitive commands (`aws`, `kubectl`, `ssh`, env vars with passwords) are included and end up in `session.yaml` which gets read back into context on every session start.

**Fix:**

```python
# Expand the exclusion list
exclude = {
    "cd", "ls", "cat", "echo", "clear", "pwd", "ll", "la", "which",
    "man", "history", "git", "vim", "nano", "code", "less", "more",
    "aws", "gcloud", "kubectl", "ssh", "scp", "curl", "wget", "export",
    "source", "sudo", "su", "env", "printenv", "set", "unset",
}

# Strip anything that looks like it contains a secret
import re
SECRET_PATTERNS = [re.compile(p) for p in [
    r"(?i)(password|passwd|secret|token|key|api_key)\s*[=:]",
    r"(?i)--password\s+\S+",
]]

def _is_safe(cmd: str) -> bool:
    return not any(p.search(cmd) for p in SECRET_PATTERNS)
```

---

### H-6 · Runtime deps listed as `Recommends` instead of `Depends`

**File:** `DEBIAN/control`

**Problem:** `click`, `pydantic`, `pyyaml`, `rich`, `tiktoken`, `watchdog` are under `Recommends`. Running `apt install --no-install-recommends ctxpack` (common in Docker/CI) installs the package without them. The tool immediately crashes with `ModuleNotFoundError` on first use.

**Fix:**

```
# DEBIAN/control
Depends: python3 (>= 3.11),
         python3-pip (>= 20.0),
         python3-click (>= 8.1),
         python3-yaml (>= 6.0),
         python3-pydantic (>= 2.0),
         python3-rich (>= 13.0),
         python3-watchdog (>= 3.0)
# Note: tiktoken has no python3-tiktoken in Ubuntu main;
# keep as postinst pip install or bundle it.
Recommends: python3-tiktoken
```

---

### H-7 · `changelog` maintainer field is blank — lintian error

**File:** `DEBIAN/changelog` (inside `changelog.gz`)

**Problem:** The changelog contains `-- ctxpack contributors <>` with an empty email address. This causes lintian errors `no-human-maintainer` and `malformed-debian-changelog-entry`. Debian policy requires a valid RFC 2822 name + email. Any PPA or apt mirror will reject the package.

**Fix:**

```
ctxpack (0.1.0-1) unstable; urgency=medium

  * Initial release

 -- Kaarthikeya <kaarthikeya@example.com>  Wed, 21 May 2026 15:56:00 +0530
```

---

## Medium Priority

### M-1 · `ContextTooLargeError` in save flow crashes silently

**File:** `session.py` — `_on_session_end`

**Problem:** `compiler.compile()` can raise `ContextTooLargeError` if priority ≤3 sections push past `hard_limit`. This is not caught in `_on_session_end()` or `save()`. The exception propagates into the watcher thread and is swallowed — the session is lost with no user feedback.

**Fix:**

```python
from ctxpack.contracts.errors import ContextTooLargeError
try:
    compiled = compile_context(self._schema, session_ctx_input, self._config)
except ContextTooLargeError as e:
    sys.stderr.write(f"ctxpack warning: {e}\n")
    compiled = compile_context(
        self._schema, session_ctx_input, self._config,
        budget=self._config.token_budget.hard_limit - 1
    )
```

---

### M-2 · `ShellInstaller._shells_dir` path is wrong for `.deb` installs

**File:** `installer.py`

**Problem:** `ShellInstaller.__init__` sets `self._shells_dir = Path(__file__).parent.parent / 'shells'`. For a `.deb` install, `__file__` is `/usr/lib/python3/dist-packages/ctxpack/installer.py`, so `parent.parent` resolves to `/usr/lib/python3/dist-packages/` — not `/usr/share/ctxpack/shells/` where the shell scripts actually live. `install-shell` silently fails to source any scripts.

**Fix:**

```python
class ShellInstaller:
    def __init__(self) -> None:
        pkg_shells = Path("/usr/share/ctxpack/shells")
        rel_shells = Path(__file__).resolve().parent.parent / "shells"
        self._shells_dir = pkg_shells if pkg_shells.exists() else rel_shells
```

---

### M-3 · MCP server speaks plain HTTP, not the MCP protocol

**File:** `mcp_server.py`

**Problem:** The server implements a plain HTTP REST API on port 6754 with custom GET/POST paths. This is not the Model Context Protocol (JSON-RPC 2.0 over stdio or SSE). Claude Code's `/ctxpack` integration and any real MCP client will not connect to it. The `serve` command and its documentation are misleading.

**Fix:**

```python
# Option A — implement proper MCP stdio transport
import sys, json

def serve_stdio():
    for line in sys.stdin:
        req = json.loads(line)
        method = req.get("method")
        if method == "tools/list":
            result = {"tools": [...]}
        elif method == "tools/call":
            result = handle_tool_call(req["params"])
        sys.stdout.write(json.dumps({"id": req["id"], "result": result}) + "\n")
        sys.stdout.flush()

# Option B — add httpx + anyio as hard deps and implement SSE transport
# (already declared in extras: pip install ctxpack[mcp])
```

---

### M-4 · `audit` command registered as `audit-cmd` — mismatch with all docs

**File:** `cli.py`

**Problem:** The function is named `audit_cmd`, which Click exposes as `audit-cmd`. Every piece of documentation — README, steps.md command hierarchy, and Quick Reference Card — shows `ctxpack audit`. Users get `Error: No such command 'audit'`.

**Fix:**

```python
# cli.py — add explicit name to the decorator
@main.command(name="audit")
def audit_cmd() -> None:
    """Run context audit."""
    ...
```

---

### M-5 · `session.yaml` datetime serialization loses timezone on reload

**File:** `session.py` — `_save_current_session` / `_load_session`

**Problem:** `yaml.dump(session.model_dump())` serializes `saved_at` inconsistently across Pydantic versions — sometimes as a native `datetime`, sometimes as an ISO string. On reload, `SessionCtx(**data)` with a naive string loses timezone info. Prune logic comparing naive vs aware datetimes can raise `TypeError`.

**Fix:**

```python
# In _save_current_session — force ISO string serialization:
data = session.model_dump()
data["saved_at"] = session.saved_at.isoformat()
session_path.write_text(yaml.dump(data, default_flow_style=False, sort_keys=False))

# In _load_session — normalise on read:
if isinstance(data.get("saved_at"), str):
    from datetime import datetime, timezone
    data["saved_at"] = datetime.fromisoformat(data["saved_at"])
```

---

### M-6 · Bare `ctxpack` invocation injects context to stdout — breaks piping

**File:** `session.py` — `_inject_context`

**Problem:** The session start writes the context block to `sys.stdout` between sentinel lines. Any pipe or redirect (`ctxpack > ctx.txt`, `ctxpack | head`) gets the context mixed with normal output. The `CLAUDE_CODE` env var escape hatch is undocumented.

**Fix:**

```python
# Add --emit / --quiet options to the bare invocation
@click.group(invoke_without_command=True)
@click.option("--emit", type=click.Choice(["print", "file", "none"]), default="print")
@click.option("--quiet", is_flag=True)
@click.pass_context
def main(ctx, version, emit, quiet):
    ...
    if emit == "none" or quiet:
        return
    elif emit == "file":
        (repo_root / ".ctx" / ".injected_context").write_text(prompt)
    else:
        sys.stdout.write(prompt)
```

---

### M-7 · `steps.md` inconsistently names the audit command

**File:** `steps.md`

**Problem:** Section 2 command hierarchy shows `audit-cmd`; the Quick Reference Card shows `ctxpack audit`; the README command table shows `ctxpack audit`. Three sources, two different values. Once M-4 is fixed, update the docs to match.

**Fix:** After applying M-4 (CLI rename), update `steps.md` Section 2 hierarchy entry from `audit-cmd` to `audit` and verify all three documentation locations are consistent.

---

### M-8 · `dist-info` embedded in `.deb` conflicts with pip

**File:** `.deb` — `ctxpack-0.1.0.dist-info/`

**Problem:** The `RECORD` file is embedded inside the `.deb`'s `dist-info`. If a user also has the package installed via `pip`, pip's integrity verification reads `RECORD` and recalculates sha256 checksums. The `.deb` places files at `/usr/lib/python3/dist-packages/` but pip expects its own `site-packages` path. This causes `pip list --verify` to report corrupt checksums and `pip uninstall` to fail silently.

**Fix:**

```bash
# In build-deb.sh — remove dist-info from the .deb entirely:
rm -rf debian/ctxpack/usr/lib/python3/dist-packages/ctxpack-0.1.0.dist-info/

# dpkg manages the file list independently via its own database.
# Document that pip install and dpkg -i are mutually exclusive install paths.
```

---

## Low Priority / Polish

### L-1 · README session loop ASCII diagram uses wrong command syntax

**File:** `README.md` (inside `README.md.gz`), `steps.md`

**Problem:** The ASCII diagram shows `/ctxpack save` as the save command. The actual command is `ctxpack save`. The `/ctxpack` alias only works after `ctxpack install-shell`, and the diagram implies it works before that step.

**Fix:**

```
# Correct the diagram:
ctxpack         ctxpack save       ctxpack
    │               │                  │
    v               v                  v
 [LOAD]  ──►  [EXTRACT+SAVE]  ──►  [RESTORE]

# Add a note: "/ctxpack" requires "ctxpack install-shell" first
```

---

### L-2 · `ctxpack` and `ctxpack-cli` are identical files, not a symlink

**File:** `.deb` — `/usr/bin/ctxpack` and `/usr/bin/ctxpack-cli`

**Problem:** Both binaries are byte-for-byte identical copies. They should be a symlink to save space and prevent the two copies drifting out of sync in future builds.

**Fix:**

```bash
# In build-deb.sh, after placing /usr/bin/ctxpack:
ln -sf ctxpack debian/ctxpack/usr/bin/ctxpack-cli
```

---

### L-3 · `.ctxignore` is created by `init` but never read by the extractor

**File:** `extractor.py`

**Problem:** `scaffold()` creates a `.ctxignore` file with patterns like `*.pyc`, `__pycache__/`, `.venv/`. `ContextExtractor.extract()` never loads or applies this file. All repo files including build artifacts and `node_modules` entries are listed as `changed_files`, inflating the context.

**Fix:**

```python
# In extractor.py — add a _load_ctxignore method:
def _load_ctxignore(self) -> list[str]:
    path = self.repo_path / ".ctxignore"
    if not path.exists():
        return []
    return [l.strip() for l in path.read_text().splitlines()
            if l.strip() and not l.startswith("#")]

# Filter all_files after collection:
import fnmatch
ignore = self._load_ctxignore()
all_files = [f for f in all_files
             if not any(fnmatch.fnmatch(f, p) for p in ignore)]
```

---

### L-4 · `history_keep_days` config has no effect — no prune command or auto-prune

**File:** `cli.py`, `session.py`

**Problem:** `HistoryManager.prune()` is implemented and `config.session.history_keep_days` is documented and scaffolded. But no CLI command calls `prune()`, and it is not called automatically on `save` or `start`. Old snapshots accumulate indefinitely regardless of the configured retention.

**Fix:**

```python
# Add to cli.py:
@main.command()
@click.option("--days", type=int, default=None)
def prune(days: int | None) -> None:
    """Prune old history snapshots."""
    repo_root = _find_repo_root(Path.cwd())
    if not repo_root:
        console.print("[red]No .ctx/ found.[/red]")
        raise SystemExit(1)
    config = _load_repo_config(repo_root)
    keep = days or config.session.history_keep_days
    result = HistoryManager().prune(repo_root, keep_days=keep)
    if result.ok:
        console.print(f"[green]Pruned snapshots older than {keep} days.[/green]")

# Also call prune() at the end of HistoryManager.save()
```

---

## Fix Order Recommendation

```
Phase 1 — Blockers (must ship):
  B-4  Fix .deb file ownership (build script)
  B-5  Fix postinst pip-as-root (packaging)
  B-1  Fix save command (cli.py)
  B-2  Wire restore command (cli.py + history.py)
  B-3  Wire watch command (cli.py + watcher.py)

Phase 2 — High (before any public release):
  H-3  Fix git diff --since bug (extractor.py)
  H-4  Fix pinned history list parsing (history.py)
  H-1  Fix session_number counter (session.py)
  H-6  Move deps to Depends (DEBIAN/control)
  H-7  Fix changelog maintainer (DEBIAN/changelog)
  H-2  Fix verifier ? re-prompt (verifier.py)
  H-5  Harden shell history extraction (extractor.py)

Phase 3 — Medium / Low (follow-up PR):
  M-4  Rename audit-cmd → audit (cli.py)
  M-2  Fix ShellInstaller path (installer.py)
  M-3  Implement real MCP protocol (mcp_server.py)
  M-1  Catch ContextTooLargeError in save (session.py)
  M-5  Fix datetime serialization (session.py)
  M-6  Add --quiet / --emit to bare invocation (cli.py)
  M-7  Fix steps.md audit command name (docs)
  M-8  Remove dist-info from .deb (build-deb.sh)
  L-1  Fix ASCII diagram in README (docs)
  L-2  Make ctxpack-cli a symlink (build-deb.sh)
  L-3  Apply .ctxignore in extractor (extractor.py)
  L-4  Add prune command + auto-prune (cli.py + history.py)
```
