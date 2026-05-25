from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from ctxpack.contracts.type_aliases import ShellType

_SHELL_SCRIPTS: dict[ShellType, tuple[str, str]] = {
    "bash": ("ctxpack.bash", "~/.bashrc"),
    "zsh": ("ctxpack.zsh", "~/.zshrc"),
    "fish": ("ctxpack.fish", "~/.config/fish/config.fish"),
    "powershell": ("ctxpack.ps1", "$PROFILE"),
}


class ShellInstaller:
    def __init__(self) -> None:
        pkg_shells = Path("/usr/share/ctxpack/shells")
        rel_shells = Path(__file__).resolve().parent.parent / "shells"
        self._shells_dir = pkg_shells if pkg_shells.exists() else rel_shells

    def detect_shell(self) -> ShellType:
        shell = os.environ.get("SHELL", "")
        if "zsh" in shell:
            return "zsh"
        elif "fish" in shell:
            return "fish"
        elif "bash" in shell:
            return "bash"
        if os.environ.get("PSMODULEPATH"):
            return "powershell"
        return "bash"

    def install(self, shell: ShellType | None = None, force: bool = False) -> None:
        target_shell = shell or self.detect_shell()
        if target_shell not in _SHELL_SCRIPTS:
            raise ValueError(f"Unsupported shell: {target_shell}")

        script_name, rc_file = _SHELL_SCRIPTS[target_shell]
        script_path = self._shells_dir / script_name

        if target_shell == "powershell":
            self._install_powershell(script_path)
            return

        rc_path = Path(rc_file.replace("~", str(Path.home())))
        if not rc_path.exists():
            rc_path.parent.mkdir(parents=True, exist_ok=True)
            rc_path.write_text("")

        source_line = "\n# ctxpack shell integration\nalias /ctxpack='ctxpack-cli'\n"
        content = rc_path.read_text()

        if source_line.strip() in content and not force:
            print(f"ctxpack already installed in {rc_path}")
            return

        with rc_path.open("a") as f:
            f.write(source_line)

        print(f"Installed ctxpack shell integration in {rc_path}")
        print(f"Run: source {rc_path}")

    def uninstall(self, shell: ShellType | None = None) -> bool:
        target_shell = shell or self.detect_shell()
        if target_shell not in _SHELL_SCRIPTS:
            return False

        _, rc_file = _SHELL_SCRIPTS[target_shell]
        if target_shell == "powershell":
            return self._uninstall_powershell()

        rc_path = Path(rc_file.replace("~", str(Path.home())))
        if not rc_path.exists():
            return False

        content = rc_path.read_text()
        lines = [ln for ln in content.split("\n") if "ctxpack" not in ln]
        rc_path.write_text("\n".join(lines))
        return True

    def _install_powershell(self, script_path: Path) -> None:
        profile_cmd = "powershell -NoProfile -Command 'echo $PROFILE'"
        try:
            result = subprocess.run(profile_cmd, shell=True, capture_output=True, text=True)
            profile = Path(result.stdout.strip())
            profile.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(str(script_path), str(profile))
            print(f"Installed ctxpack in PowerShell profile: {profile}")
        except Exception as e:
            print(f"Could not install PowerShell profile: {e}")

    def _uninstall_powershell(self) -> bool:
        try:
            result = subprocess.run(
                'powershell -NoProfile -Command "echo $PROFILE"',
                shell=True,
                capture_output=True,
                text=True,
            )
            profile = Path(result.stdout.strip())
            if profile.exists():
                profile.unlink()
                return True
        except Exception:
            pass
        return False
