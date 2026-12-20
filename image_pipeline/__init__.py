"""Image Generation Pipeline: deterministic procedural image generation.

Public surface: PipelineAPI (dict-in/dict-out), ImagePipeline, models,
palettes, styles, prompt parsing, composition, renderers, filters,
job queue, storage, reporting, templates, validation, and config.
"""
from .api import VERSION, PipelineAPI
from .config import PipelineConfig
from .errors import (ConfigurationError, NotFoundError, PipelineError,
                     QueueError, RenderError, StorageError, ValidationError)
from .job_queue import JobQueue
from .models import Dimensions, GenerationRequest, GenerationResult, ImageArtifact, Job
from .palette import get_palette, palette_names
from .pipeline import ImagePipeline
from .prompt import expand_prompt, parse_prompt
from .storage import JsonStore
from .style import get_style, style_names

__version__ = VERSION
__all__ = [
    "VERSION", "__version__", "PipelineAPI", "ImagePipeline", "PipelineConfig",
    "JsonStore", "JobQueue", "GenerationRequest", "GenerationResult",
    "ImageArtifact", "Job", "Dimensions", "parse_prompt", "expand_prompt",
    "get_palette", "palette_names", "get_style", "style_names",
    "PipelineError", "ValidationError", "NotFoundError", "StorageError",
    "QueueError", "RenderError", "ConfigurationError",
]
