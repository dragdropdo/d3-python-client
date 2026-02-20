"""
Tests for D3 Python Client
"""
import os
import tempfile
import time
from unittest.mock import patch, MagicMock

import pytest
import responses

from dragdropdo_sdk import Dragdropdo
from dragdropdo_sdk.types import (
    DragdropdoConfig,
    UploadFileOptions,
    SupportedOperationOptions,
    OperationOptions,
    StatusOptions,
    PollStatusOptions,
)
from dragdropdo_sdk.errors import D3ValidationError, D3APIError, D3UploadError

API_BASE = "https://api-dev.dragdropdo.com"


class TestDragdropdo:
    """Test suite for Dragdropdo"""

    @pytest.fixture
    def client(self):
        """Create a test client instance"""
        config = DragdropdoConfig(
            api_key="test-key",
            base_url=API_BASE,
            timeout=30000
        )
        return Dragdropdo(config)

    @pytest.fixture
    def temp_file(self):
        """Create a temporary test file"""
        tmp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        # Write 6MB of data
        content = b"a" * (6 * 1024 * 1024)
        tmp_file.write(content)
        tmp_file.close()
        yield tmp_file.name
        os.unlink(tmp_file.name)

    def test_new_client_validation(self):
        """Test client initialization validation"""
        # Test missing API key
        with pytest.raises(D3ValidationError, match="API key is required"):
            config = DragdropdoConfig(api_key="")
            Dragdropdo(config)

        # Test valid client
        config = DragdropdoConfig(api_key="test-key")
        client = Dragdropdo(config)
        assert client is not None
        assert client.api_key == "test-key"

    @responses.activate
    def test_upload_file_multipart_flow(self, client, temp_file):
        """Test file upload with multipart flow"""
        # Mock presigned URL request
        responses.add(
            responses.POST,
            f"{API_BASE}/v1/external/upload",
            json={
                "data": {
                    "file_key": "file-key-123",
                    "upload_id": "upload-id-456",
                    "presigned_urls": [
                        "https://upload.d3.com/part1",
                        "https://upload.d3.com/part2",
                    ],
                }
            },
            status=200,
        )

        # Mock part uploads
        responses.add(
            responses.PUT,
            "https://upload.d3.com/part1",
            headers={"ETag": '"etag-part-1"'},
            status=200,
        )
        responses.add(
            responses.PUT,
            "https://upload.d3.com/part2",
            headers={"ETag": '"etag-part-2"'},
            status=200,
        )

        # Mock complete upload
        responses.add(
            responses.POST,
            f"{API_BASE}/v1/external/complete-upload",
            json={
                "data": {
                    "message": "Upload completed successfully",
                    "file_key": "file-key-123",
                }
            },
            status=200,
        )

        # Perform upload
        options = UploadFileOptions(
            file=temp_file,
            file_name="test.pdf",
            mime_type="application/pdf",
            parts=2,
        )

        result = client.upload_file(options)

        # Verify results
        assert result.file_key == "file-key-123"
        assert result.upload_id == "upload-id-456"
        assert len(result.presigned_urls) == 2

    @responses.activate
    def test_create_operation_and_poll_status(self, client):
        """Test creating an operation and polling status"""
        # Mock create operation
        responses.add(
            responses.POST,
            f"{API_BASE}/v1/external/do",
            json={"data": {"main_task_id": "task-123"}},
            status=200,
        )

        # Mock status calls (queued then completed)
        responses.add(
            responses.GET,
            f"{API_BASE}/v1/external/status/task-123",
            json={
                "data": {
                    "operation_status": "queued",
                    "files_data": [
                        {"file_key": "file-key-123", "status": "queued"}
                    ],
                }
            },
            status=200,
        )
        responses.add(
            responses.GET,
            f"{API_BASE}/v1/external/status/task-123",
            json={
                "data": {
                    "operation_status": "completed",
                    "files_data": [
                        {
                            "file_key": "file-key-123",
                            "status": "completed",
                            "download_link": "https://files.d3.com/output.png",
                        }
                    ],
                }
            },
            status=200,
        )

        # Create operation
        operation = client.convert(["file-key-123"], "png")
        assert operation.main_task_id == "task-123"

        # Poll status
        poll_options = PollStatusOptions(
            main_task_id=operation.main_task_id,
            interval=5,  # 5ms
            timeout=1000,  # 1 second
        )

        status = client.poll_status(poll_options)

        assert status.operation_status == "completed"
        assert len(status.files_data) > 0
        assert "files.d3.com" in status.files_data[0].download_link

    @responses.activate
    def test_check_supported_operation(self, client):
        """Test checking supported operations"""
        responses.add(
            responses.POST,
            f"{API_BASE}/v1/external/supported-operation",
            json={
                "data": {
                    "supported": True,
                    "ext": "pdf",
                    "available_actions": ["convert", "compress", "merge"],
                }
            },
            status=200,
        )

        options = SupportedOperationOptions(ext="pdf")
        result = client.check_supported_operation(options)

        assert result.supported is True
        assert result.ext == "pdf"
        assert "convert" in result.available_actions

    @responses.activate
    def test_convert_convenience_method(self, client):
        """Test convert convenience method"""
        responses.add(
            responses.POST,
            f"{API_BASE}/v1/external/do",
            json={"data": {"main_task_id": "task-123"}},
            status=200,
        )

        result = client.convert(["file-key-123"], "png")
        assert result.main_task_id == "task-123"

        # Verify request body
        request = responses.calls[0].request
        import json
        body = json.loads(request.body)
        assert body["action"] == "convert"
        assert body["file_keys"] == ["file-key-123"]
        assert body["parameters"]["convert_to"] == "png"

    @responses.activate
    def test_compress_convenience_method(self, client):
        """Test compress convenience method"""
        responses.add(
            responses.POST,
            f"{API_BASE}/v1/external/do",
            json={"data": {"main_task_id": "task-456"}},
            status=200,
        )

        result = client.compress(["file-key-123"], "recommended")
        assert result.main_task_id == "task-456"

        # Verify request body
        request = responses.calls[0].request
        import json
        body = json.loads(request.body)
        assert body["action"] == "compress"
        assert body["parameters"]["compression_value"] == "recommended"

    @responses.activate
    def test_get_status(self, client):
        """Test getting operation status"""
        responses.add(
            responses.GET,
            f"{API_BASE}/v1/external/status/task-123",
            json={
                "data": {
                    "operation_status": "completed",
                    "files_data": [
                        {
                            "file_key": "file-key-123",
                            "status": "completed",
                            "download_link": "https://files.d3.com/output.png",
                        }
                    ],
                }
            },
            status=200,
        )

        options = StatusOptions(main_task_id="task-123")
        status = client.get_status(options)

        assert status.operation_status == "completed"
        assert len(status.files_data) == 1
        assert status.files_data[0].file_key == "file-key-123"

