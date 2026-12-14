class ApiError(Exception):
    """A failure to report to the client. Services raise it; one handler formats it."""

    def __init__(self, status, code, message, fields=None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.fields = fields or {}
