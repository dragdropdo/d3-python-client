# DragDropDo SDK - Python

Official Python client library for the D3 Business API. This library provides a simple and elegant interface for developers to interact with D3's file processing services.

## Features

- ✅ **File Upload** - Upload files with automatic multipart handling
- ✅ **Operation Support** - Check which operations are available for file types
- ✅ **File Operations** - Convert, compress, merge, zip, and more
- ✅ **Status Polling** - Built-in polling for operation status
- ✅ **Type Hints** - Full type annotations included
- ✅ **Error Handling** - Comprehensive error types and messages
- ✅ **Progress Tracking** - Upload progress callbacks

## Installation

```bash
pip install dragdropdo-sdk
```

## Quick Start

```python
from dragdropdo_sdk import Dragdropdo, D3ClientConfig

# Initialize the client
client = Dragdropdo(
    api_key="your-api-key-here",
    base_url="https://api.d3.com",  # Optional, defaults to https://api.d3.com
    timeout=30000,  # Optional, defaults to 30000ms
)

# Upload a file
upload_result = client.upload_file(
    file="/path/to/document.pdf",
    file_name="document.pdf",
    mime_type="application/pdf",
)

print(f"File key: {upload_result.file_key}")

# Check if convert to PNG is supported
supported = client.check_supported_operation(
    ext="pdf",
    action="convert",
    parameters={"convert_to": "png"},
)

if supported.supported:
    # Convert PDF to PNG
    operation = client.convert([upload_result.file_key], "png")

    # Poll for completion
    status = client.poll_status(
        main_task_id=operation.main_task_id,
        interval=2000,  # Check every 2 seconds
        on_update=lambda status: print(f"Status: {status.operation_status}"),
    )

    if status.operation_status == "completed":
        print(
            "Download links:",
            [f.download_link for f in status.files_data],
        )
```

## API Reference

### Initialization

#### `Dragdropdo(config: D3ClientConfig)`

Create a new Dragdropdo client instance.

**Parameters:**

- `api_key` (required) - Your D3 API key
- `base_url` (optional) - Base URL of the D3 API (default: `'https://api.d3.com'`)
- `timeout` (optional) - Request timeout in milliseconds (default: `30000`)
- `headers` (optional) - Custom headers to include in all requests

**Example:**

```python
client = Dragdropdo(
    api_key="your-api-key",
    base_url="https://api.d3.com",
    timeout=30000,
)
```

---

### File Upload

#### `upload_file(options: UploadFileOptions) -> UploadResponse`

Upload a file to D3 storage. This method handles the complete upload flow including multipart uploads.

**Parameters:**

- `file` (required) - File path (string)
- `file_name` (required) - Original file name
- `mime_type` (optional) - MIME type (auto-detected if not provided)
- `parts` (optional) - Number of parts for multipart upload (auto-calculated if not provided)
- `on_progress` (optional) - Progress callback function

**Returns:** `UploadResponse` with `file_key` and `presigned_urls`

**Example:**

```python
# Upload from file path
result = client.upload_file(
    file="/path/to/file.pdf",
    file_name="document.pdf",
    mime_type="application/pdf",
    on_progress=lambda progress: print(f"Upload: {progress.percentage}%"),
)
```

---

### Check Supported Operations

#### `check_supported_operation(options: SupportedOperationOptions) -> SupportedOperationResponse`

Check which operations are supported for a file extension.

**Parameters:**

- `ext` (required) - File extension (e.g., `'pdf'`, `'jpg'`)
- `action` (optional) - Specific action to check (e.g., `'convert'`, `'compress'`)
- `parameters` (optional) - Parameters for validation (e.g., `{'convert_to': 'png'}`)

**Returns:** `SupportedOperationResponse` with support information

**Example:**

```python
# Get all available actions for PDF
result = client.check_supported_operation(ext="pdf")
print("Available actions:", result.available_actions)
# Output: ['CONVERT', 'COMPRESS', 'MERGE', 'LOCK', 'UNLOCK', ...]

# Check if convert to PNG is supported
result = client.check_supported_operation(
    ext="pdf",
    action="convert",
    parameters={"convert_to": "png"},
)
print("Supported:", result.supported)  # True or False
```

---

### Create Operations

#### `create_operation(options: OperationOptions) -> OperationResponse`

Create a file operation (convert, compress, merge, zip, etc.).

**Parameters:**

- `action` (required) - Action to perform: `'convert'`, `'compress'`, `'merge'`, `'zip'`, `'share'`, `'lock'`, `'unlock'`, `'reset_password'`
- `file_keys` (required) - Array of file keys from upload
- `parameters` (optional) - Action-specific parameters
- `notes` (optional) - User metadata

**Returns:** `OperationResponse` with `main_task_id`

**Example:**

```python
# Convert PDF to PNG
result = client.create_operation(
    action="convert",
    file_keys=["file-key-123"],
    parameters={"convert_to": "png"},
    notes={"userId": "user-123"},
)

# Compress PDF
result = client.create_operation(
    action="compress",
    file_keys=["file-key-123"],
    parameters={"compression_value": "recommended"},
)

# Merge multiple PDFs
result = client.create_operation(
    action="merge",
    file_keys=["file-key-1", "file-key-2", "file-key-3"],
)
```

#### Convenience Methods

The client also provides convenience methods for common operations:

**Convert:**

```python
await client.convert(file_keys, convert_to, notes=None)
# Example: client.convert(['file-key-123'], 'png')
```

**Compress:**

```python
client.compress(file_keys, compression_value='recommended', notes=None)
# Example: client.compress(['file-key-123'], 'recommended')
```

**Merge:**

```python
client.merge(file_keys, notes=None)
# Example: client.merge(['file-key-1', 'file-key-2'])
```

**Zip:**

```python
client.zip(file_keys, notes=None)
# Example: client.zip(['file-key-1', 'file-key-2'])
```

**Share:**

```python
client.share(file_keys, notes=None)
# Example: client.share(['file-key-123'])
```

**Lock PDF:**

```python
client.lock_pdf(file_keys, password, notes=None)
# Example: client.lock_pdf(['file-key-123'], 'secure-password')
```

**Unlock PDF:**

```python
client.unlock_pdf(file_keys, password, notes=None)
# Example: client.unlock_pdf(['file-key-123'], 'password')
```

**Reset PDF Password:**

```python
client.reset_pdf_password(file_keys, old_password, new_password, notes=None)
# Example: client.reset_pdf_password(['file-key-123'], 'old', 'new')
```

---

### Get Status

#### `get_status(options: StatusOptions) -> StatusResponse`

Get the current status of an operation.

**Parameters:**

- `main_task_id` (required) - Main task ID from operation creation
- `file_task_id` (optional) - Specific file task ID

**Returns:** `StatusResponse` with operation and file statuses

**Example:**

```python
# Get main task status
status = client.get_status(main_task_id="task-123")

# Get specific file task status
status = client.get_status(
    main_task_id="task-123",
    file_task_id="file-task-456",
)

print("Operation status:", status.operation_status)
# Possible values: 'queued', 'running', 'completed', 'failed'

if status.operation_status == "completed":
    for file in status.files_data:
        print(f"File {file.file_key}: {file.status}")
        if file.download_link:
            print(f"Download: {file.download_link}")
```

#### `poll_status(options: PollStatusOptions) -> StatusResponse`

Poll operation status until completion or failure.

**Parameters:**

- `main_task_id` (required) - Main task ID
- `file_task_id` (optional) - Specific file task ID
- `interval` (optional) - Polling interval in milliseconds (default: `2000`)
- `timeout` (optional) - Maximum polling duration in milliseconds (default: `300000` = 5 minutes)
- `on_update` (optional) - Callback for each status update

**Returns:** `StatusResponse` with final status

**Example:**

```python
status = client.poll_status(
    main_task_id="task-123",
    interval=2000,  # Check every 2 seconds
    timeout=300000,  # 5 minutes max
    on_update=lambda status: print(f"Status: {status.operation_status}"),
)

if status.operation_status == "completed":
    print("All files processed successfully!")
    for file in status.files_data:
        print(f"Download: {file.download_link}")
elif status.operation_status == "failed":
    print("Operation failed")
    for file in status.files_data:
        if file.error_message:
            print(f"Error: {file.error_message}")
```

---

## Complete Workflow Example

Here's a complete example showing the typical workflow:

```python
from dragdropdo_sdk import Dragdropdo, D3APIError, D3ValidationError

async def process_file():
    # Initialize client
    client = Dragdropdo(
        api_key=os.getenv("D3_API_KEY"),
        base_url="https://api.d3.com",
    )

    try:
        # Step 1: Upload file
        print("Uploading file...")
        upload_result = client.upload_file(
            file="./document.pdf",
            file_name="document.pdf",
            on_progress=lambda progress: print(f"Upload progress: {progress.percentage}%"),
        )
        print(f"Upload complete. File key: {upload_result.file_key}")

        # Step 2: Check if operation is supported
        print("Checking supported operations...")
        supported = client.check_supported_operation(
            ext="pdf",
            action="convert",
            parameters={"convert_to": "png"},
        )

        if not supported.supported:
            raise ValueError("Convert to PNG is not supported for PDF")

        # Step 3: Create operation
        print("Creating convert operation...")
        operation = client.convert(
            [upload_result.file_key],
            "png",
            notes={"userId": "user-123", "source": "api"},
        )
        print(f"Operation created. Task ID: {operation.main_task_id}")

        # Step 4: Poll for completion
        print("Waiting for operation to complete...")
        status = client.poll_status(
            main_task_id=operation.main_task_id,
            interval=2000,
            on_update=lambda status: print(f"Status: {status.operation_status}"),
        )

        # Step 5: Handle result
        if status.operation_status == "completed":
            print("Operation completed successfully!")
            for index, file in enumerate(status.files_data, 1):
                print(f"File {index}:")
                print(f"  Status: {file.status}")
                print(f"  Download: {file.download_link}")
        else:
            print("Operation failed")
            for file in status.files_data:
                if file.error_message:
                    print(f"Error: {file.error_message}")
    except D3APIError as e:
        print(f"API Error ({e.status_code}): {e.message}")
    except D3ValidationError as e:
        print(f"Validation Error: {e.message}")
    except Exception as e:
        print(f"Error: {e}")

process_file()
```

---

## Error Handling

The client provides several error types for better error handling:

```python
from dragdropdo_sdk import (
    D3ClientError,
    D3APIError,
    D3ValidationError,
    D3UploadError,
    D3TimeoutError,
)

try:
    client.upload_file(...)
except D3APIError as e:
    # API returned an error
    print(f"API Error ({e.status_code}): {e.message}")
    print(f"Error code: {e.code}")
    print(f"Details: {e.details}")
except D3ValidationError as e:
    # Validation error (missing required fields, etc.)
    print(f"Validation Error: {e.message}")
except D3UploadError as e:
    # Upload-specific error
    print(f"Upload Error: {e.message}")
except D3TimeoutError as e:
    # Timeout error (from polling)
    print(f"Timeout: {e.message}")
except Exception as e:
    # Other errors
    print(f"Error: {e}")
```

---

## Supported Operations

### Convert

Convert files from one format to another.

**Parameters:**

- `convert_to` (required) - Target format (e.g., `'pdf'`, `'png'`, `'docx'`)

**Example:**

```python
client.convert(["file-key-123"], "png")
```

### Compress

Compress files to reduce size.

**Parameters:**

- `compression_value` (required) - Compression level (e.g., `'recommended'`, `'high'`, `'low'`)

**Example:**

```python
client.compress(["file-key-123"], "recommended")
```

### Merge

Merge multiple files into one.

**Example:**

```python
client.merge(["file-key-1", "file-key-2", "file-key-3"])
```

### Zip

Create a ZIP archive from multiple files.

**Example:**

```python
client.zip(["file-key-1", "file-key-2"])
```

### Share

Generate shareable links for files.

**Example:**

```python
client.share(["file-key-123"])
```

### Lock PDF

Protect PDF with password.

**Parameters:**

- `password` (required) - Password to protect the PDF

**Example:**

```python
client.lock_pdf(["file-key-123"], "secure-password")
```

### Unlock PDF

Remove password protection from PDF.

**Parameters:**

- `password` (required) - Current password

**Example:**

```python
client.unlock_pdf(["file-key-123"], "password")
```

### Reset PDF Password

Change PDF password.

**Parameters:**

- `old_password` (required) - Current password
- `new_password` (required) - New password

**Example:**

```python
client.reset_pdf_password(["file-key-123"], "old-password", "new-password")
```

---

## Requirements

- Python 3.8 or higher
- pip

---

## License

ISC

---

## Support

For API documentation and support, visit [D3 Developer Portal](https://developer.d3.com).
