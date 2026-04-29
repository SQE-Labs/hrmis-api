import os
from pathlib import Path

import pytest

from src.clients.assets_client import AssetsClient
from src.endpoints.assets import ASSET_BULK_NEW
from tests.utils.api_path import api_path


ASSET_BULK_FILE_PATH_ENV = "ASSET_BULK_FILE_PATH"
DEFAULT_BULK_FILE = Path("tests/test_data/sample_assets_bulk_update.xlsx")


def _xlsx_multipart_from_bytes(name: str, content: bytes) -> dict:
    return {
        "name": name,
        "mimeType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "buffer": content,
    }


@pytest.mark.smoke
@pytest.mark.regression
@pytest.mark.module_assets
def test_asset_bulk_upload_excel(ctx):
    """Upload bulk asset Excel and verify API status code."""
    configured_path = os.getenv(ASSET_BULK_FILE_PATH_ENV)
    file_path = Path(configured_path) if configured_path else DEFAULT_BULK_FILE

    if not file_path.exists():
        pytest.skip(
            f"Bulk upload file not found. Set {ASSET_BULK_FILE_PATH_ENV} or place file at {DEFAULT_BULK_FILE}."
        )

    file_part = {
        "name": file_path.name,
        "mimeType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "buffer": file_path.read_bytes(),
    }

    client = AssetsClient(ctx)
    response = client.bulk_new_upload(file_part)

    # Backend currently returns 200 with either success details or row-level validation messages.
    assert response.status == 200, response.text()
    assert response.text().strip(), "Bulk upload response body is empty"


@pytest.mark.regression
@pytest.mark.module_assets
def test_asset_bulk_upload_superadmin_allowed(api_superadmin):
    file_path = DEFAULT_BULK_FILE
    if not file_path.exists():
        pytest.skip(f"Bulk upload file not found at {DEFAULT_BULK_FILE}")

    response = api_superadmin.post(
        api_path(ASSET_BULK_NEW),
        multipart={"file": _xlsx_multipart_from_bytes(file_path.name, file_path.read_bytes())},
    )

    assert response.status == 200, f"Expected 200, got {response.status}: {response.text()}"
    assert response.text().strip(), "Bulk upload response body is empty"


