class CtxpackError(Exception):
    """Base exception for all ctxpack errors."""

    def __init__(self, message: str, subsystem: str | None = None) -> None:
        self.subsystem = subsystem
        super().__init__(message)


class ConfigError(CtxpackError):
    """Configuration loading or validation error."""

    def __init__(self, message: str) -> None:
        super().__init__(message, subsystem="config")


class SchemaError(CtxpackError):
    """Schema loading or validation error."""

    def __init__(self, message: str) -> None:
        super().__init__(message, subsystem="schema")


class ContextTooLargeError(CtxpackError):
    """Context exceeds token budget and cannot be reduced further."""

    def __init__(self, token_count: int, hard_limit: int) -> None:
        self.token_count = token_count
        self.hard_limit = hard_limit
        super().__init__(
            f"Context too large: {token_count} tokens exceeds hard limit of {hard_limit}",
            subsystem="compiler",
        )


class ContractViolationError(CtxpackError):
    """Pydantic contract validation error."""

    def __init__(self, message: str) -> None:
        super().__init__(message, subsystem="contracts")


class AtomicWriteError(CtxpackError):
    """Atomic file write failed after retries."""

    def __init__(self, path: str, retries: int) -> None:
        self.path = path
        self.retries = retries
        super().__init__(
            f"Atomic write failed for {path} after {retries} retries",
            subsystem="io",
        )


class GitOperationError(CtxpackError):
    """Git operation timed out or failed."""

    def __init__(self, message: str, command: str | None = None) -> None:
        self.command = command
        super().__init__(message, subsystem="git")


class WatcherError(CtxpackError):
    """Watcher thread error."""

    def __init__(self, message: str) -> None:
        super().__init__(message, subsystem="watcher")


class MCPError(CtxpackError):
    """MCP server error."""

    def __init__(self, message: str) -> None:
        super().__init__(message, subsystem="mcp")
