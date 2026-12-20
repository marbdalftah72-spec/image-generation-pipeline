"""Typed errors for the image generation pipeline."""


class PipelineError(Exception):
    """Base error carrying a stable machine-readable code."""

    code = "pipeline_error"

    def __init__(self, message, *, code=None, details=None):
        super().__init__(message)
        self.message = message
        if code:
            self.code = code
        self.details = dict(details or {})

    def to_dict(self):
        return {"error": self.code, "message": self.message, "details": self.details}


class ValidationError(PipelineError):
    code = "validation_error"


class NotFoundError(PipelineError):
    code = "not_found"


class ConflictError(PipelineError):
    code = "conflict"


class RenderError(PipelineError):
    code = "render_error"


class StorageError(PipelineError):
    code = "storage_error"


class QueueError(PipelineError):
    code = "queue_error"


class ConfigurationError(PipelineError):
    code = "configuration_error"
