from typing import Literal

ShellType = Literal["bash", "zsh", "fish", "powershell"]

InjectionMode = Literal["claude_code", "mcp", "print"]

SessionEndTrigger = Literal["sighup", "idle", "explicit", "commit"]

DriftWarningType = Literal["stale_file", "resolved_issue", "stale_schema"]

EventType = Literal[
    "SESSION_START",
    "SESSION_END",
    "CONTEXT_INJECTED",
    "CONTEXT_VERIFIED",
    "CONTEXT_SAVED",
    "DRIFT_DETECTED",
    "ERROR_DETECTED",
    "CONFIG_CHANGED",
    "NOTE_ADDED",
]

EmitFormat = Literal["yaml", "system", "mcp"]
