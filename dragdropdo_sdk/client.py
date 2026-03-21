"""
D3 Business API Client

A Python client library for interacting with the D3 Business API.
Provides methods for file uploads, operations, and status checking.
"""

import os
import time
import mimetypes
from typing import Optional, Dict, List, Any, Callable
import requests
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
from .errors import (
    D3ClientError,
    D3APIError,
    D3ValidationError,
    D3UploadError,
    D3TimeoutError,
)


class Dragdropdo:
    """D3 Business API Client"""

    def __init__(self, config: D3ClientConfig):
        """
        Create a new Dragdropdo Client instance

        Args:
            config: Client configuration

        Example:
            ```python
            client = Dragdropdo(
                api_key='your-api-key',
                base_url='https://api-dev.dragdropdo.com',
                timeout=30000
            )
            ```
        """
        if not config.api_key:
            raise D3ValidationError("API key is required")

        self.api_key = config.api_key
        self.base_url = (config.base_url or "https://api-dev.dragdropdo.com").rstrip("/")
        self.timeout = config.timeout or 30000
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
            **(config.headers or {}),
        }

    def _request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        json: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Make an HTTP request to the API"""
        url = f"{self.base_url}{endpoint}"
        try:
            response = requests.request(
                method=method,
                url=url,
                headers=self.headers,
                json=json or data,
                timeout=self.timeout / 1000,  # Convert ms to seconds
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            if e.response is not None:
                try:
                    error_data = e.response.json()
                    message = (
                        error_data.get("message")
                        or error_data.get("error")
                        or str(e)
                        or "API request failed"
                    )
                    code = error_data.get("code")
                    raise D3APIError(message, e.response.status_code, code, error_data)
                except ValueError:
                    raise D3APIError(str(e), e.response.status_code)
            raise D3APIError(str(e), 500)
        except requests.exceptions.RequestException as e:
            raise D3ClientError(f"Network error: {str(e)}")

    def upload_file(self, options: UploadFileOptions) -> UploadResponse:
        """
        Upload a file to D3 storage

        This method handles the complete upload flow:
        1. Request presigned URLs from the API
        2. Upload file parts to presigned URLs
        3. Return the file key for use in operations

        Args:
            options: Upload options

        Returns:
            UploadResponse with file key

        Example:
            ```python
            result = client.upload_file(
                file='/path/to/file.pdf',
                file_name='document.pdf',
                mime_type='application/pdf',
                on_progress=lambda progress: print(f"Upload: {progress.percentage}%")
            )
            print(f"File key: {result.file_key}")
            ```
        """
        if not options.file_name:
            raise D3ValidationError("file_name is required")

        if not isinstance(options.file, str):
            raise D3ValidationError("file must be a file path string")

        if not os.path.exists(options.file):
            raise D3ValidationError(f"File not found: {options.file}")

        file_size = os.path.getsize(options.file)

        # Calculate parts if not provided
        chunk_size = 5 * 1024 * 1024  # 5MB per part
        calculated_parts = options.parts or (file_size + chunk_size - 1) // chunk_size
        actual_parts = max(1, min(calculated_parts, 100))  # Limit to 100 parts

        # Detect MIME type if not provided
        detected_mime_type = options.mime_type
        if not detected_mime_type:
            ext = os.path.splitext(options.file_name)[1].lower()
            detected_mime_type, _ = mimetypes.guess_type(options.file_name)
            if not detected_mime_type:
                detected_mime_type = self._get_mime_type(ext) or "application/octet-stream"

        try:
            # Step 1: Request presigned URLs
            upload_response = self._request(
                "POST",
                "/api/v1/initiate-upload",
                json={
                    "file_name": options.file_name,
                    "size": file_size,
                    "mime_type": detected_mime_type,
                    "parts": actual_parts,
                },
            )

            upload_data = upload_response["data"]
            file_key = upload_data["file_key"]
            upload_id = upload_data["upload_id"]
            presigned_urls = upload_data["presigned_urls"]
            object_name = upload_data.get("object_name")

            if len(presigned_urls) != actual_parts:
                raise D3UploadError(
                    f"Mismatch: requested {actual_parts} parts but received {len(presigned_urls)} presigned URLs"
                )

            if not upload_id:
                raise D3UploadError("Upload ID not received from server")

            # Step 2: Upload file parts and capture ETags
            chunk_size_per_part = (file_size + actual_parts - 1) // actual_parts
            bytes_uploaded = 0
            upload_parts = []

            with open(options.file, "rb") as f:
                for i in range(actual_parts):
                    start = i * chunk_size_per_part
                    end = min(start + chunk_size_per_part, file_size)
                    part_size = end - start

                    # Read chunk
                    f.seek(start)
                    chunk = f.read(part_size)

                    # Upload chunk and capture ETag from response headers
                    put_response = requests.put(
                        presigned_urls[i],
                        data=chunk,
                        headers={"Content-Type": detected_mime_type},
                    )
                    put_response.raise_for_status()

                    # Extract ETag from response
                    etag = put_response.headers.get("etag") or put_response.headers.get("ETag") or ""
                    if not etag:
                        raise D3UploadError(f"Failed to get ETag for part {i + 1}")

                    upload_parts.append(
                        {
                            "etag": etag.strip('"'),  # Remove quotes if present
                            "part_number": i + 1,
                        }
                    )

                    bytes_uploaded += part_size

                    # Report progress
                    if options.on_progress:
                        progress = UploadProgress(
                            current_part=i + 1,
                            total_parts=actual_parts,
                            bytes_uploaded=bytes_uploaded,
                            total_bytes=file_size,
                            percentage=round((bytes_uploaded / file_size) * 100),
                        )
                        options.on_progress(progress)

            # Step 3: Complete the multipart upload
            try:
                self._request(
                    "POST",
                    "/api/v1/complete-upload",
                    json={
                        "file_key": file_key,
                        "upload_id": upload_id,
                        "object_name": object_name,
                        "parts": upload_parts,
                    },
                )
            except D3ClientError as e:
                raise D3UploadError(f"Failed to complete upload: {e.message}", e)

            return UploadResponse(
                file_key=file_key,
                upload_id=upload_id,
                presigned_urls=presigned_urls,
                object_name=object_name,
            )
        except (D3ClientError, D3APIError):
            raise
        except Exception as e:
            raise D3UploadError(f"Upload failed: {str(e)}", e)

    def check_supported_operation(
        self, options: SupportedOperationOptions
    ) -> SupportedOperationResponse:
        """
        Check if an operation is supported for a file extension

        Args:
            options: Supported operation options

        Returns:
            SupportedOperationResponse with support information

        Example:
            ```python
            # Check all available actions for PDF
            result = client.check_supported_operation(ext='pdf')
            print(f"Available actions: {result.available_actions}")

            # Check if convert to PNG is supported
            result = client.check_supported_operation(
                ext='pdf',
                action='convert',
                parameters={'convert_to': 'png'}
            )
            print(f"Supported: {result.supported}")
            ```
        """
        if not options.ext:
            raise D3ValidationError("Extension (ext) is required")

        try:
            response = self._request(
                "POST",
                "/api/v1/supported-operation",
                json={
                    "ext": options.ext,
                    "action": options.action,
                    "parameters": options.parameters,
                },
            )

            data = response["data"]
            return SupportedOperationResponse(
                supported=data.get("supported", False),
                ext=data.get("ext", options.ext),
                action=data.get("action"),
                available_actions=data.get("available_actions"),
                parameters=data.get("parameters"),
            )
        except (D3ClientError, D3APIError):
            raise
        except Exception as e:
            raise D3ClientError(f"Failed to check supported operation: {str(e)}", details=e)

    def create_operation(self, options: OperationOptions) -> OperationResponse:
        """
        Create a file operation (convert, compress, merge, zip, etc.)

        Args:
            options: Operation options

        Returns:
            OperationResponse with main task ID

        Example:
            ```python
            # Convert PDF to PNG
            result = client.create_operation(
                action='convert',
                file_keys=['file-key-123'],
                parameters={'convert_to': 'png'}
            )
            ```
        """
        if not options.action:
            raise D3ValidationError("Action is required")
        if not options.file_keys or len(options.file_keys) == 0:
            raise D3ValidationError("At least one file key is required")

        try:
            response = self._request(
                "POST",
                "/api/v1/do",
                json={
                    "action": options.action,
                    "file_keys": options.file_keys,
                    "parameters": options.parameters,
                    "notes": options.notes,
                },
            )

            data = response["data"]
            # Map snake_case to camelCase
            main_task_id = data.get("main_task_id") or data.get("mainTaskId")
            return OperationResponse(main_task_id=main_task_id)
        except (D3ClientError, D3APIError):
            raise
        except Exception as e:
            raise D3ClientError(f"Failed to create operation: {str(e)}", details=e)

    # Convenience methods
    def convert(
        self,
        file_keys: List[str],
        convert_to: str,
        notes: Optional[Dict[str, str]] = None,
    ) -> OperationResponse:
        """Convert files to a different format"""
        return self.create_operation(
            OperationOptions(
                action="convert",
                file_keys=file_keys,
                parameters={"convert_to": convert_to},
                notes=notes,
            )
        )

    def compress(
        self,
        file_keys: List[str],
        compression_value: str = "recommended",
        notes: Optional[Dict[str, str]] = None,
    ) -> OperationResponse:
        """Compress files"""
        return self.create_operation(
            OperationOptions(
                action="compress",
                file_keys=file_keys,
                parameters={"compression_value": compression_value},
                notes=notes,
            )
        )

    def merge(
        self,
        file_keys: List[str],
        notes: Optional[Dict[str, str]] = None,
    ) -> OperationResponse:
        """Merge multiple files"""
        return self.create_operation(
            OperationOptions(action="merge", file_keys=file_keys, notes=notes)
        )

    def zip(
        self,
        file_keys: List[str],
        notes: Optional[Dict[str, str]] = None,
    ) -> OperationResponse:
        """Create a ZIP archive from files"""
        return self.create_operation(
            OperationOptions(action="zip", file_keys=file_keys, notes=notes)
        )

    def share(
        self,
        file_keys: List[str],
        notes: Optional[Dict[str, str]] = None,
    ) -> OperationResponse:
        """Share files (generate shareable links)"""
        return self.create_operation(
            OperationOptions(action="share", file_keys=file_keys, notes=notes)
        )

    def lock_pdf(
        self,
        file_keys: List[str],
        password: str,
        notes: Optional[Dict[str, str]] = None,
    ) -> OperationResponse:
        """Lock PDF with password"""
        return self.create_operation(
            OperationOptions(
                action="lock",
                file_keys=file_keys,
                parameters={"password": password},
                notes=notes,
            )
        )

    def unlock_pdf(
        self,
        file_keys: List[str],
        password: str,
        notes: Optional[Dict[str, str]] = None,
    ) -> OperationResponse:
        """Unlock PDF with password"""
        return self.create_operation(
            OperationOptions(
                action="unlock",
                file_keys=file_keys,
                parameters={"password": password},
                notes=notes,
            )
        )

    def reset_pdf_password(
        self,
        file_keys: List[str],
        old_password: str,
        new_password: str,
        notes: Optional[Dict[str, str]] = None,
    ) -> OperationResponse:
        """Reset PDF password"""
        return self.create_operation(
            OperationOptions(
                action="reset_password",
                file_keys=file_keys,
                parameters={
                    "old_password": old_password,
                    "new_password": new_password,
                },
                notes=notes,
            )
        )

    def get_status(self, options: StatusOptions) -> StatusResponse:
        """
        Get operation status

        Args:
            options: Status options

        Returns:
            StatusResponse with operation and file statuses

        Example:
            ```python
            # Get main task status
            status = client.get_status(main_task_id='task-123')

            # Get specific file task status
            status = client.get_status(
                main_task_id='task-123',
                file_task_id='file-task-456'
            )
            ```
        """
        if not options.main_task_id:
            raise D3ValidationError("main_task_id is required")

        try:
            url = f"/api/v1/status/{options.main_task_id}"
            if options.file_task_id:
                url += f"/{options.file_task_id}"

            response = self._request("GET", url)
            data = response["data"]

            # Map snake_case to camelCase
            files_data_raw = data.get("files_data") or data.get("filesData") or []
            files_data = [
                FileTaskStatus(
                    file_key=f.get("file_key") or f.get("fileKey") or "",
                    status=f.get("status", "queued").lower(),
                    download_link=f.get("download_link") or f.get("downloadLink"),
                    error_code=f.get("error_code") or f.get("errorCode"),
                    error_message=f.get("error_message") or f.get("errorMessage"),
                )
                for f in files_data_raw
            ]

            operation_status = (data.get("operation_status") or data.get("operationStatus") or "queued").lower()
            return StatusResponse(
                operation_status=operation_status,
                files_data=files_data,
            )
        except (D3ClientError, D3APIError):
            raise
        except Exception as e:
            raise D3ClientError(f"Failed to get status: {str(e)}", details=e)

    def poll_status(self, options: PollStatusOptions) -> StatusResponse:
        """
        Poll operation status until completion or failure

        Args:
            options: Poll status options

        Returns:
            StatusResponse with final status

        Example:
            ```python
            status = client.poll_status(
                main_task_id='task-123',
                interval=2000,  # Check every 2 seconds
                timeout=300000,  # 5 minutes max
                on_update=lambda status: print(f"Status: {status.operation_status}")
            )

            if status.operation_status == 'completed':
                print("Download links:", [f.download_link for f in status.files_data])
            ```
        """
        interval = options.interval or 2000
        timeout = options.timeout or 300000
        start_time = time.time() * 1000  # Convert to milliseconds

        while True:
            # Check timeout
            if (time.time() * 1000) - start_time > timeout:
                raise D3TimeoutError(f"Polling timed out after {timeout}ms")

            # Get status
            status = self.get_status(options)

            # Call update callback
            if options.on_update:
                options.on_update(status)

            # Check if completed or failed
            if status.operation_status in ("completed", "failed"):
                return status

            # Wait before next poll
            time.sleep(interval / 1000)  # Convert ms to seconds

    def _get_mime_type(self, ext: str) -> Optional[str]:
        """Get MIME type from file extension"""
        mime_types = {
            ".pdf": "application/pdf",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".gif": "image/gif",
            ".webp": "image/webp",
            ".doc": "application/msword",
            ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            ".xls": "application/vnd.ms-excel",
            ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            ".zip": "application/zip",
            ".txt": "text/plain",
            ".mp4": "video/mp4",
            ".mp3": "audio/mpeg",
        }

        return mime_types.get(ext.lower())

