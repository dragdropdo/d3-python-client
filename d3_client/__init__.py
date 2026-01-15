"""
D3 Python Client Library

Official Python client for the D3 Business API
"""

from .client import D3Client
from .errors import (
    D3ClientError,
    D3APIError,
    D3ValidationError,
    D3UploadError,
    D3TimeoutError,
)
from .types import (
    D3ClientConfig,
    UploadFileOptions,
    UploadResponse,
    UploadProgress,
    SupportedOperationOptions,
    SupportedOperationResponse,
    OperationOptions,
    OperationResponse,
    StatusOptions,
    StatusResponse,
    PollStatusOptions,
    FileTaskStatus,
)

__all__ = [
    "D3Client",
    "D3ClientError",
    "D3APIError",
    "D3ValidationError",
    "D3UploadError",
    "D3TimeoutError",
    "D3ClientConfig",
    "UploadFileOptions",
    "UploadResponse",
    "UploadProgress",
    "SupportedOperationOptions",
    "SupportedOperationResponse",
    "OperationOptions",
    "OperationResponse",
    "StatusOptions",
    "StatusResponse",
    "PollStatusOptions",
    "FileTaskStatus",
]

__version__ = "1.0.0"

