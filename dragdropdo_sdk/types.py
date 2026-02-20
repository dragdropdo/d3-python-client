"""
Type definitions for D3 Business API Client
"""

from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass


@dataclass
class D3ClientConfig:
    """Configuration for D3 Client"""
    api_key: str
    base_url: Optional[str] = None
    timeout: Optional[int] = None
    headers: Optional[Dict[str, str]] = None


@dataclass
class UploadFileOptions:
    """Options for file upload"""
    file: str  # File path
    file_name: str
    mime_type: Optional[str] = None
    parts: Optional[int] = None
    on_progress: Optional[Callable[["UploadProgress"], None]] = None


@dataclass
class UploadProgress:
    """Upload progress information"""
    current_part: int
    total_parts: int
    bytes_uploaded: int
    total_bytes: int
    percentage: int


@dataclass
class UploadResponse:
    """Response from file upload"""
    file_key: str
    upload_id: str
    presigned_urls: List[str]
    object_name: Optional[str] = None
    # CamelCase aliases for compatibility
    @property
    def fileKey(self) -> str:
        return self.file_key
    
    @property
    def uploadId(self) -> str:
        return self.upload_id
    
    @property
    def presignedUrls(self) -> List[str]:
        return self.presigned_urls

    @property
    def objectName(self) -> Optional[str]:
        return self.object_name


@dataclass
class SupportedOperationOptions:
    """Options for checking supported operations"""
    ext: str
    action: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None


@dataclass
class SupportedOperationResponse:
    """Response from supported operation check"""
    supported: bool
    ext: str
    action: Optional[str] = None
    available_actions: Optional[List[str]] = None
    parameters: Optional[Dict[str, Any]] = None


@dataclass
class OperationOptions:
    """Options for creating an operation"""
    action: str  # 'convert', 'compress', 'merge', 'zip', 'share', 'lock', 'unlock', 'reset_password'
    file_keys: List[str]
    parameters: Optional[Dict[str, Any]] = None
    notes: Optional[Dict[str, str]] = None


@dataclass
class OperationResponse:
    """Response from operation creation"""
    main_task_id: str
    
    @property
    def mainTaskId(self) -> str:
        return self.main_task_id


@dataclass
class FileTaskStatus:
    """Status of a file task"""
    file_key: str
    status: str  # 'queued' | 'running' | 'completed' | 'failed'
    download_link: Optional[str] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None


@dataclass
class StatusOptions:
    """Options for getting status"""
    main_task_id: str
    file_task_id: Optional[str] = None


@dataclass
class StatusResponse:
    """Response from status check"""
    operation_status: str  # 'queued' | 'running' | 'completed' | 'failed'
    files_data: List[FileTaskStatus]
    
    @property
    def operationStatus(self) -> str:
        return self.operation_status
    
    @property
    def filesData(self) -> List[FileTaskStatus]:
        return self.files_data


@dataclass
class PollStatusOptions(StatusOptions):
    """Options for polling status"""
    interval: Optional[int] = None
    timeout: Optional[int] = None
    on_update: Optional[Callable[[StatusResponse], None]] = None


@dataclass
class D3Error:
    """Base error interface"""
    message: str
    status_code: Optional[int] = None
    code: Optional[int] = None
    details: Optional[Any] = None

