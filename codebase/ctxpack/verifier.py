from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import yaml

from ctxpack.contracts.models import Config, SessionCtx, TokenBudgetConfig
from ctxpack.contracts.results import VerifyResult

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.text import Text
    _HAS_RICH = True
except ImportError:
    _HAS_RICH = False

    class _FallbackConsole:
        def print(self, *args: object, **kwargs: object) -> None:
            import sys
            text = str(args[0]) if args else ""
            import re
            text = re.sub(r'\[/?\w+\]', '', text)
            text = text.replace('[bold]', '').replace('[/bold]', '')
            sys.stdout.write(text + "\n")

    class _FallbackPanel:  # noqa: SIM119
        def __init__(self, content: str = "", title: str = "", border_style: str = "") -> None:  # noqa: ARG002
            self._content = content
        def __str__(self) -> str:
            import re
            return re.sub(r'\[/?\w+\]', '', self._content)

    Console = _FallbackConsole  # type: ignore[assignment,misc]
    Panel = _FallbackPanel  # type: ignore[assignment,misc]
    Text = str  # type: ignore[assignment,misc]


class SessionVerifier:
    def __init__(self, console: Console | None = None) -> None:
        self.console = console or Console()

    def verify(
        self,
        extracted: SessionCtx,
        previous: SessionCtx | None = None,
        config: Config | None = None,
        dropped_sections: list[str] | None = None,
    ) -> VerifyResult:
        config = config or Config()
        token_budget = config.token_budget

        if not sys.stdin.isatty():
            return VerifyResult(
                ok=True,
                confirmed=True,
                token_used=extracted.token_count,
                token_budget=token_budget.reserved,
            )

        if config.session.auto_confirm:
            return VerifyResult(
                ok=True,
                confirmed=True,
                token_used=extracted.token_count,
                token_budget=token_budget.reserved,
            )

        self._display_panel(extracted, previous, token_budget, dropped_sections)

        verify_timeout = config.session.verify_timeout_seconds if config else 300
        return self._get_user_input(
            extracted, token_budget, timeout=verify_timeout,
        )

    def _display_panel(
        self,
        extracted: SessionCtx,
        previous: SessionCtx | None,
        token_budget: TokenBudgetConfig,
        dropped_sections: list[str] | None = None,
    ) -> None:
        used = extracted.token_count
        budget = token_budget.reserved
        if used < token_budget.warn_at:
            color = "green"
        elif used < token_budget.hard_limit:
            color = "yellow"
        else:
            color = "red"

        token_text = Text(f"{used}/{budget} tok", style=color)
        content = f"Session #{extracted.session_number}\n"
        content += f"Project: {extracted.project_name}\n"
        content += f"Task: {extracted.context.task or 'none'}\n"
        content += f"Files: {len(extracted.context.active_files)}\n"
        content += f"Issues: {len(extracted.context.known_issues)}\n"
        content += f"Notes: {len(extracted.context.notes)}\n"

        if previous and previous.context:
            diff_parts: list[str] = []
            prev_files = set(previous.context.active_files)
            curr_files = set(extracted.context.active_files)
            new_files = curr_files - prev_files
            removed_files = prev_files - curr_files
            if new_files:
                diff_parts.append(f"+{len(new_files)} files")
            if removed_files:
                diff_parts.append(f"-{len(removed_files)} files")
            if diff_parts:
                content += "Changes: " + ", ".join(diff_parts) + "\n"

        if dropped_sections:
            content += f"\n[yellow]Dropped: {', '.join(dropped_sections)}[/yellow]\n"

        panel = Panel(
            content,
            title=f"[bold]ctxpack — session ended[/bold] {token_text}",
            border_style="cyan",
        )
        self.console.print(panel)

    def _get_user_input(
        self,
        extracted: SessionCtx,
        token_budget: TokenBudgetConfig,
        timeout: int | None = None,
    ) -> VerifyResult:
        effective_timeout = timeout or 300
        result: VerifyResult | None = None
        event = threading.Event()

        def waiter() -> None:
            nonlocal result
            try:
                inp = input("[c]onfirm [e]dit [s]kip [?]help: ").strip().lower()
                if inp == "c":
                    result = VerifyResult(
                        ok=True,
                        confirmed=True,
                        token_used=extracted.token_count,
                        token_budget=token_budget.reserved,
                    )
                elif inp == "e":
                    edited = self._open_editor(extracted)
                    result = VerifyResult(
                        ok=True,
                        confirmed=True,
                        edited=True,
                        token_used=edited.token_count,
                        token_budget=token_budget.reserved,
                    )
                elif inp == "s":
                    result = VerifyResult(
                        ok=True,
                        skipped=True,
                        token_used=extracted.token_count,
                        token_budget=token_budget.reserved,
                    )
                elif inp == "?":
                    self.console.print("[cyan]c[/cyan]: save and confirm")
                    self.console.print("[cyan]e[/cyan]: edit context in editor")
                    self.console.print("[cyan]s[/cyan]: skip (don't save)")
                    inp = input("[c]onfirm [e]dit [s]kip: ").strip().lower()
                    if inp == "c":
                        result = VerifyResult(
                            ok=True,
                            confirmed=True,
                            token_used=extracted.token_count,
                            token_budget=token_budget.reserved,
                        )
                    elif inp == "e":
                        edited = self._open_editor(extracted)
                        result = VerifyResult(
                            ok=True,
                            confirmed=True,
                            edited=True,
                            token_used=edited.token_count,
                            token_budget=token_budget.reserved,
                        )
                    elif inp == "s":
                        result = VerifyResult(
                            ok=True,
                            skipped=True,
                            token_used=extracted.token_count,
                            token_budget=token_budget.reserved,
                        )
                    else:
                        self.console.print("[red]Invalid choice[/red]")
                    event.set()
                    return
                else:
                    self.console.print("[red]Invalid choice[/red]")
                    event.set()
                    return
            except (EOFError, KeyboardInterrupt):
                result = VerifyResult(
                    ok=True,
                    confirmed=True,
                    timed_out=True,
                    token_used=extracted.token_count,
                    token_budget=token_budget.reserved,
                )
            finally:
                event.set()

        t = threading.Thread(target=waiter, daemon=True)
        t.start()
        timed_out = not event.wait(timeout=effective_timeout)

        if timed_out:
            return VerifyResult(
                ok=True,
                confirmed=True,
                timed_out=True,
                token_used=extracted.token_count,
                token_budget=token_budget.reserved,
            )

        return result or VerifyResult(
            ok=True,
            confirmed=True,
            token_used=extracted.token_count,
            token_budget=token_budget.reserved,
        )

    def _open_editor(self, session: SessionCtx) -> SessionCtx:
        editor = (
            os.environ.get("VISUAL")
            or os.environ.get("EDITOR")
            or "nano"
        )
        try:
            dump = yaml.dump(session.model_dump(), default_flow_style=False, sort_keys=False)
            with tempfile.NamedTemporaryFile(
                mode="w",
                suffix=".yaml",
                delete=False,
            ) as tmp:
                tmp.write(dump)
                tmp_path = tmp.name

            subprocess.run([editor, tmp_path], check=True)

            edited = yaml.safe_load(Path(tmp_path).read_text())
            result = SessionCtx(**edited)
            Path(tmp_path).unlink(missing_ok=True)
            return result
        except (subprocess.CalledProcessError, FileNotFoundError):
            self.console.print("[yellow]Editor failed, using original[/yellow]")
            return session
