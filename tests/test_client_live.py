"""
Live API tests for D3 Python Client

These tests make real API calls and require:
- RUN_LIVE_TESTS=1 environment variable
- D3_API_KEY environment variable with a valid API key
"""
import os
import tempfile
import pytest
import requests
from dragdropdo_sdk import Dragdropdo
from dragdropdo_sdk.types import (
    DragdropdoConfig,
    UploadFileOptions,
    PollStatusOptions,
)

API_BASE = os.getenv("D3_BASE_URL", "https://api-dev.dragdropdo.com")
API_KEY = os.getenv("D3_API_KEY")
RUN_LIVE = os.getenv("RUN_LIVE_TESTS") == "1"


@pytest.mark.skipif(
    not (RUN_LIVE and API_KEY),
    reason="Skipping live API tests. Set RUN_LIVE_TESTS=1 and D3_API_KEY to run."
)
class TestDragdropdoLive:
    """Live API test suite for Dragdropdo"""

    @pytest.fixture
    def client(self):
        """Create a test client instance with live API key"""
        if not API_KEY:
            pytest.skip("D3_API_KEY is required for live tests")
        
        config = DragdropdoConfig(
            api_key=API_KEY,
            base_url=API_BASE,
            timeout=120000  # 120 seconds
        )
        return Dragdropdo(config)

    def test_upload_convert_poll_download(self, client):
        """Test full workflow: upload, convert, poll, download"""
        # Create temporary test file
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as tmp_file:
            tmp_file.write("hello world")
            tmp_file_path = tmp_file.name

        try:
            print("[live-test] Uploading file...")
            upload_options = UploadFileOptions(
                file=tmp_file_path,
                file_name="hello.txt",
                mime_type="text/plain",
                parts=1,
            )
            upload = client.upload_file(upload_options)
            print(f"[live-test] Upload result: file_key={upload.file_key}, upload_id={upload.upload_id}")

            print("[live-test] Starting convert...")
            file_key = upload.file_key
            operation = client.convert([file_key], "png")
            print(f"[live-test] Operation: main_task_id={operation.main_task_id}")

            print("[live-test] Polling status...")
            poll_options = PollStatusOptions(
                main_task_id=operation.main_task_id,
                interval=3000,  # 3 seconds
                timeout=60000,  # 60 seconds
            )
            status = client.poll_status(poll_options)
            print(f"[live-test] Final status: operation_status={status.operation_status}")

            op_status = status.operation_status or getattr(status, 'operationStatus', None)
            assert op_status == "completed"
            files_data = status.files_data or getattr(status, 'filesData', [])
            assert len(files_data) > 0

            link = files_data[0].download_link or getattr(files_data[0], 'downloadLink', None)
            assert link is not None

            if link:
                print("[live-test] Downloading output...")
                response = requests.get(link)
                assert response.status_code == 200
                assert len(response.content) > 0
                print(f"[live-test] Downloaded bytes: {len(response.content)}")
        finally:
            if os.path.exists(tmp_file_path):
                os.unlink(tmp_file_path)

