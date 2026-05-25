from __future__ import annotations

from pathlib import Path

import click
import yaml

from ctxpack.audit import audit
from ctxpack.compiler import compile as compile_context
from ctxpack.compiler import emit_mcp_response, emit_system_prompt, emit_yaml
from ctxpack.config import load_config
from ctxpack.contracts.models import Config, SchemaCtx
from ctxpack.handoff import check_handoff, generate_handoff
from ctxpack.history import HistoryManager
from ctxpack.init import scaffold
from ctxpack.session import SessionManager

try:
    from rich.console import Console
    from rich.table import Table
    _HAS_RICH = True
except ImportError:
    _HAS_RICH = False

    class _FallbackConsole:
        def print(self, *args: object, **kwargs: object) -> None:
            import re
            import sys
            text = str(args[0]) if args else ""
            text = re.sub(r'\[/?\w+\]', '', text)
            text = text.replace('[bold]', '').replace('[/bold]', '')
            sys.stdout.write(text + "\n")
    Console = _FallbackConsole  # type: ignore[assignment,misc]
    Table = object  # type: ignore[assignment,misc]

console = Console()


@click.group(invoke_without_command=True)
@click.option("--version", is_flag=True, help="Show the version and exit.")
@click.option("--emit", type=click.Choice(["print", "file", "none"]),
              default=None, help="Context output mode")
@click.option("--quiet", is_flag=True, help="Suppress context output")
@click.pass_context
def main(ctx: click.Context, version: bool = False,
         emit: str | None = None, quiet: bool = False) -> None:
    """Universal session-context manager for LLM-assisted development."""
    if version:
        click.echo("ctxpack, version 0.1.0")
        return
    if ctx.invoked_subcommand is None:
        repo_root = _find_repo_root(Path.cwd())
        if not repo_root:
            console.print(
                "[yellow]No .ctx/ found. Run 'ctxpack init' first.[/yellow]",
            )
            return
        mgr = SessionManager()
        result = mgr.start(
            repo_path=repo_root, inject_mode=emit, quiet=quiet,
        )
        if result.ok:
            console.print(
                f"[green]Session started.[/green] {result.token_count} tokens",
            )
            if result.drift_warnings:
                for w in result.drift_warnings:
                    console.print(f"[yellow]drift: {w.message}[/yellow]")
        else:
            for err in result.errors:
                console.print(f"[red]{err}[/red]")


@main.command()
@click.option("--force", is_flag=True, help="Overwrite existing .ctx/")
def init(force: bool) -> None:
    """Scaffold .ctx/ directory in current repository."""
    repo_path = Path.cwd()
    result = scaffold(repo_path, force=force)
    if result.ok:
        console.print("[green]ctxpack initialized.[/green]")
        for p in result.created:
            console.print(f"  created: {p}")
    else:
        for err in result.errors:
            console.print(f"[red]error: {err}[/red]")


@main.command()
@click.option("--budget", type=int, default=None, help="Token budget override")
@click.option("--emit", type=click.Choice(["yaml", "system", "mcp"]),
              default="yaml", help="Output format")
@click.option("--out", type=click.Path(), default=None, help="Write output to file")
def compile(budget: int | None, emit: str, out: str | None) -> None:
    """Compile and emit context block."""
    repo_root = _find_repo_root(Path.cwd())
    if not repo_root:
        console.print(
            "[red]No .ctx/ directory found. Run 'ctxpack init' first.[/red]",
        )
        raise SystemExit(1)

    config = _load_repo_config(repo_root)
    schema_path = repo_root / ".ctx" / "schema.ctx.yaml"
    if not schema_path.exists():
        console.print(
            "[red]schema.ctx.yaml not found. Run 'ctxpack init' first.[/red]",
        )
        raise SystemExit(1)

    schema = SchemaCtx(**yaml.safe_load(schema_path.read_text()))

    from ctxpack.contracts.models import SessionContext
    notes = []
    notes_file = repo_root / ".ctx" / ".session_notes"
    if notes_file.exists():
        notes = [
            ln.strip() for ln in notes_file.read_text().split("\n") if ln.strip()
        ]
    session = SessionContext(notes=notes)

    compiled = compile_context(schema, session, config, budget=budget)

    if emit == "yaml":
        output = emit_yaml(compiled)
    elif emit == "system":
        output = emit_system_prompt(compiled)
    elif emit == "mcp":
        output = str(emit_mcp_response(compiled))
    else:
        output = emit_yaml(compiled)

    if out:
        Path(out).write_text(output)
        console.print(f"[green]Context written to {out}[/green]")
    else:
        console.print(output)


@main.command()
def status() -> None:
    """Show current session status."""
    repo_root = _find_repo_root(Path.cwd())
    if not repo_root:
        console.print("[yellow]No .ctx/ directory found (not initialized).[/yellow]")
        return

    schema_path = repo_root / ".ctx" / "schema.ctx.yaml"
    session_path = repo_root / ".ctx" / "session.yaml"

    if schema_path.exists():
        schema = SchemaCtx(**yaml.safe_load(schema_path.read_text()))
        console.print(f"[bold]Project:[/bold] {schema.project.name}")
        console.print(f"[bold]Domain:[/bold] {schema.project.domain}")
        console.print(f"[bold]Languages:[/bold] {', '.join(schema.project.lang)}")
    else:
        console.print("[yellow]No schema.ctx.yaml found.[/yellow]")

    if session_path.exists():
        from ctxpack.contracts.models import SessionCtx
        session = SessionCtx(**yaml.safe_load(session_path.read_text()))
        console.print(f"[bold]Session:[/bold] #{session.session_number}")
        console.print(f"[bold]Last saved:[/bold] {session.saved_at}")
        console.print(f"[bold]Token count:[/bold] {session.token_count}")
    else:
        console.print("[yellow]No session data.[/yellow]")

    watcher_active = (repo_root / ".ctx" / ".saving").exists()
    console.print(
        f"[bold]Watcher:[/bold] {'active' if watcher_active else 'idle'}",
    )


@main.command(name="audit")
def audit_cmd() -> None:
    """Run context audit."""
    repo_root = _find_repo_root(Path.cwd())
    if not repo_root:
        console.print("[red]No .ctx/ directory found.[/red]")
        raise SystemExit(1)

    config = _load_repo_config(repo_root)
    schema_path = repo_root / ".ctx" / "schema.ctx.yaml"
    session_path = repo_root / ".ctx" / "session.yaml"

    if not schema_path.exists():
        console.print("[red]schema.ctx.yaml not found.[/red]")
        raise SystemExit(1)

    schema = SchemaCtx(**yaml.safe_load(schema_path.read_text()))

    from ctxpack.contracts.models import SessionCtx
    session = None
    if session_path.exists():
        session = SessionCtx(**yaml.safe_load(session_path.read_text()))

    result = audit(schema, session, config, repo_root)
    table = Table(title="ctxpack audit")
    table.add_column("Section", style="cyan")
    table.add_column("Tokens", justify="right")
    table.add_column("Status")

    for s in result.sections:
        table.add_row(
            s.get("name", "?"),
            str(s.get("tokens", 0)),
            s.get("status", "?"),
        )

    console.print(table)
    console.print(f"Total tokens: {result.total_tokens}")

    for w in result.drift_warnings:
        console.print(f"[yellow]warning: {w.message}[/yellow]")


@main.command()
@click.argument("text", nargs=-1, required=True)
def note(text: tuple[str, ...]) -> None:
    """Append a note to the session."""
    repo_root = _find_repo_root(Path.cwd())
    if not repo_root:
        console.print("[red]No .ctx/ directory found.[/red]")
        raise SystemExit(1)

    notes_file = repo_root / ".ctx" / ".session_notes"
    line = " ".join(text)
    with notes_file.open("a") as f:
        f.write(line + "\n")
    console.print("[green]Note saved.[/green]")


@main.command()
@click.argument("date", required=False, default=None)
def restore(date: str | None) -> None:
    """Restore session from history snapshot."""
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
        date = sorted(
            entries, key=lambda e: e.date,
        )[-1].date.strftime("%Y-%m-%d_%H%M")
    try:
        session = mgr.restore(repo_root, date)
        (repo_root / ".ctx" / "session.yaml").write_text(
            yaml.dump(session.model_dump(), default_flow_style=False),
        )
        console.print(f"[green]Restored session {date}.[/green]")
    except FileNotFoundError as e:
        console.print(f"[red]{e}[/red]")
        raise SystemExit(1) from e


@main.command()
def history() -> None:
    """List all session history snapshots."""
    repo_root = _find_repo_root(Path.cwd())
    if not repo_root:
        console.print("[yellow]No .ctx/ directory found (not initialized).[/yellow]")
        return
    mgr = HistoryManager()
    entries = mgr.list(repo_root)
    if not entries:
        console.print("[yellow]No history entries found.[/yellow]")
        return
    table = Table(title="Session History")
    table.add_column("Date", style="cyan")
    table.add_column("Pinned")
    for entry in sorted(entries, key=lambda e: e.date, reverse=True):
        pinned_str = "[green]yes[/green]" if entry.pinned else "no"
        table.add_row(entry.date.strftime("%Y-%m-%d %H:%M"), pinned_str)
    console.print(table)


@main.command()
def watch() -> None:
    """Start session watcher in foreground."""
    repo_root = _find_repo_root(Path.cwd())
    if not repo_root:
        console.print("[red]No .ctx/ found.[/red]")
        raise SystemExit(1)
    mgr = SessionManager()
    result = mgr.start_watch(repo_path=repo_root)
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


@main.command()
@click.option("--days", type=int, default=None, help="Days of history to keep")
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
        console.print(
            f"[green]Pruned snapshots older than {keep} days.[/green]",
        )
    else:
        for err in result.errors:
            console.print(f"[red]{err}[/red]")


@main.command()
def serve() -> None:
    """Start MCP server."""
    try:
        from ctxpack.mcp_server import MCPServer
        server = MCPServer()
        server.start()
    except ImportError:
        console.print(
            "[yellow]Install httpx for MCP server support.[/yellow]",
        )


@main.command()
@click.option("--force", is_flag=True, help="Overwrite existing installation")
def install_shell(force: bool) -> None:
    """Install shell dispatch function."""
    try:
        from ctxpack.installer import ShellInstaller
        installer = ShellInstaller()
        installer.install(force=force)
        console.print("[green]Shell integration installed.[/green]")
    except ImportError:
        console.print("[yellow]Shell installer not available.[/yellow]")


@main.command()
def save() -> None:
    """Save current session context."""
    repo_root = _find_repo_root(Path.cwd())
    if not repo_root:
        console.print(
            "[red]No .ctx/ directory found. Run 'ctxpack init' first.[/red]",
        )
        raise SystemExit(1)
    mgr = SessionManager()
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


@main.group(invoke_without_command=True)
@click.option("--agent", type=click.Choice(["codex", "opencode", "claude", "generic"]),
              default="generic", help="Target AI agent")
@click.pass_context
def handoff(ctx: click.Context, agent: str) -> None:
    """Generate AI session handoff context file."""
    if ctx.invoked_subcommand is not None:
        return
    repo_root = _find_repo_root(Path.cwd())
    if not repo_root:
        console.print("[red]No .ctx/ found. Run 'ctxpack init' first.[/red]")
        raise SystemExit(1)

    import time
    start = time.time()
    result = generate_handoff(repo_root, agent=agent)
    elapsed = time.time() - start

    if result.ok:
        console.print(
            "[green]Handoff file generated.[/green]"
            f" ({result.token_count}/{result.budget} tokens, {elapsed:.2f}s)",
        )
        console.print(f"  Handoff: {result.path}")
        console.print(f"  State:   {result.state_path}")
        console.print(f"  Receipt: [cyan]ctxpack receipt: {result.context_hash[:12]}"
                       f" | project={_get_project_name(repo_root)}[/cyan]")
    else:
        for err in result.errors:
            console.print(f"[red]{err}[/red]")


@handoff.command(name="check")
def handoff_check() -> None:
    """Verify handoff file integrity."""
    repo_root = _find_repo_root(Path.cwd())
    if not repo_root:
        console.print("[red]No .ctx/ found. Run 'ctxpack init' first.[/red]")
        raise SystemExit(1)

    result = check_handoff(repo_root)
    if result.ok:
        console.print(
            "[green]Handoff integrity verified.[/green]"
            f" ({result.token_count}/{result.budget} tokens)",
        )
        console.print(f"  Agent: {result.agent}")
        if result.context_hash:
            console.print(
                f"  Receipt: [cyan]ctxpack receipt: {result.context_hash[:12]}"
                f" | project={_get_project_name(repo_root)}[/cyan]",
            )
    else:
        for err in result.errors:
            console.print(f"[red]{err}[/red]")
        raise SystemExit(1)


def _get_project_name(repo_root: Path) -> str:
    schema_path = repo_root / ".ctx" / "schema.ctx.yaml"
    if schema_path.exists():
        import yaml as _yaml
        data = _yaml.safe_load(schema_path.read_text())
        if isinstance(data, dict) and "project" in data:
            name = data["project"].get("name", "unknown")
            return str(name)
    return "unknown"


def _find_repo_root(path: Path) -> Path | None:
    for parent in [path] + list(path.parents):
        if (parent / ".ctx").is_dir():
            return parent
    return None


def _load_repo_config(repo_root: Path) -> Config:
    config_path = repo_root / ".ctx" / "config.yaml"
    return load_config(config_path)


if __name__ == "__main__":
    main()
