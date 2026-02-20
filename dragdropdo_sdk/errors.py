"""
Custom error classes for D3 Client
"""

from typing import Optional, Any
from .types import D3Error


class D3ClientError(Exception, D3Error):
    """Base error class for D3 Client errors"""
    
    def __init__(
        self,
        message: str,
        status_code: Optional[int] = None,
        code: Optional[int] = None,
        details: Optional[Any] = None,
    ):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details
        self.name = "D3ClientError"


class D3APIError(D3ClientError):
    """Error returned by the API"""
    
    def __init__(
        self,
        message: str,
        status_code: int,
        code: Optional[int] = None,
        details: Optional[Any] = None,
    ):
        super().__init__(message, status_code, code, details)
        self.name = "D3APIError"


class D3ValidationError(D3ClientError):
    """Client-side validation error"""
    
    def __init__(self, message: str, details: Optional[Any] = None):
        super().__init__(message, 400, None, details)
        self.name = "D3ValidationError"


class D3UploadError(D3ClientError):
    """Upload-specific error"""
    
    def __init__(self, message: str, details: Optional[Any] = None):
        super().__init__(message, None, None, details)
        self.name = "D3UploadError"


class D3TimeoutError(D3ClientError):
    """Timeout error (from polling)"""
    
    def __init__(self, message: str = "Operation timed out"):
        super().__init__(message)
        self.name = "D3TimeoutError"

