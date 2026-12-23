class LinenError(ValueError):
    """Rejected input. `code` is stable for callers; the message never contains account data."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
