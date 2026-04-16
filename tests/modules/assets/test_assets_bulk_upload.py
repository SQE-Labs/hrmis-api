import os
from io import BytesIO
from pathlib import Path

import pytest
from openpyxl import Workbook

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


def _looks_configured(value: str | None) -> bool:
    if not value:
        return False
    cleaned = value.strip()
    return bool(cleaned and not (cleaned.startswith("<") and cleaned.endswith(">")))


def _response_message(response) -> str:
    body = response.json()
    if isinstance(body, dict):
        data = body.get("data")
        if isinstance(data, dict):
            msg = data.get("message")
            if isinstance(msg, str):
                return msg
        msg = body.get("message")
        if isinstance(msg, str):
            return msg
    return response.text()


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


@pytest.mark.negative
@pytest.mark.regression
@pytest.mark.module_assets
@pytest.mark.role("superadmin")
def test_asset_bulk_upload_empty_excel_file(ctx):
    """Upload a structurally valid but empty Excel workbook and expect validation failure."""
    wb = Workbook()
    buf = BytesIO()
    wb.save(buf)

    response = ctx.post(
        api_path(ASSET_BULK_NEW),
        multipart={"file": _xlsx_multipart_from_bytes("asset_empty.xlsx", buf.getvalue())},
    )

    assert response.status == 200, f"Expected 200 with validation message, got {response.status}: {response.text()}"
    assert "empty" in _response_message(response).lower(), response.text()


@pytest.mark.negative
@pytest.mark.regression
@pytest.mark.module_assets
@pytest.mark.role("superadmin")
def test_asset_bulk_upload_invalid_file_format(ctx):
    """Upload a non-Excel file and expect type/validation rejection."""
    response = ctx.post(
        api_path(ASSET_BULK_NEW),
        multipart={
            "file": {
                "name": "asset_invalid.txt",
                "mimeType": "text/plain",
                "buffer": b"not-an-excel-file",
            }
        },
    )

    assert response.status == 200, f"Expected 200 with validation message, got {response.status}: {response.text()}"
    message = _response_message(response).lower()
    assert "not a valid ooxml" in message or "error processing" in message, response.text()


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


@pytest.mark.negative
@pytest.mark.regression
@pytest.mark.module_assets
@pytest.mark.parametrize(
    "role_name,fixture_name,user_env",
    [
        ("hr", "api_hr", "HR_USER"),
        ("employee", "api_employee", "EMPLOYEE_USER"),
        ("l1", "api_l1", "ASSET_L1_USER"),
        ("l2", "api_l2", "ASSET_L2_USER"),
        ("l3", "api_l3", "ASSET_L3_USER"),
        ("store", "api_store", "ASSET_STORE_USER"),
    ],
)
def test_asset_bulk_upload_non_superadmin_forbidden(request, role_name, fixture_name, user_env):
    role_user = os.getenv(user_env)
    superadmin_user = os.getenv("SUPERADMIN_USER")
    if not _looks_configured(role_user) or role_user == superadmin_user:
        pytest.skip(
            f"Skipping {role_name} RBAC check: {user_env} is not configured as a distinct non-superadmin user."
        )

    file_path = DEFAULT_BULK_FILE
    if not file_path.exists():
        pytest.skip(f"Bulk upload file not found at {DEFAULT_BULK_FILE}")

    role_ctx = request.getfixturevalue(fixture_name)
    response = role_ctx.post(
        api_path(ASSET_BULK_NEW),
        multipart={"file": _xlsx_multipart_from_bytes(file_path.name, file_path.read_bytes())},
    )

    assert response.status == 403, f"Expected 403 for role={role_name}, got {response.status}: {response.text()}"
