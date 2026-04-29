import os
from datetime import date, timedelta
import time

import pytest

from src.clients.project_client import ProjectClient


def _extract_items(body):
    if isinstance(body, dict) and "data" in body:
        inner = body["data"]
        if isinstance(inner, dict) and "data" in inner:
            return inner["data"] if isinstance(inner["data"], list) else []
        if isinstance(inner, list):
            return inner
    if isinstance(body, list):
        return body
    return []


def _first_id(items):
    for item in items:
        for key in ("id", "userId", "employeeId", "value"):
            val = item.get(key) if isinstance(item, dict) else None
            if isinstance(val, int):
                return val
            if isinstance(val, str) and val.isdigit():
                return int(val)
    return None


@pytest.mark.module_project
@pytest.mark.regression
@pytest.mark.role("superadmin")
def test_create_project_and_verify_in_list(ctx):
    client = ProjectClient(ctx)

    pm_id = _first_id(_extract_items(client.list_project_managers().json()))
    ps_id = _first_id(_extract_items(client.list_principal_sponsors().json()))
    lba_id = _first_id(_extract_items(client.list_lead_business_analysts().json()))

    assert pm_id is not None, "Project Manager list did not return a usable id"
    assert ps_id is not None, "Principal Sponsor list did not return a usable id"
    assert lba_id is not None, "Lead Business Analyst list did not return a usable id"

    today = date.today()
    project_name = f"API Auto Project {int(time.time())}"

    payload = {
        "projectName": project_name,
        "projectType": os.getenv("TEST_PROJECT_TYPE", "MULESOFT_INTEGRATION"),
        "deliveryLead": int(os.getenv("TEST_PROJECT_DELIVERY_LEAD_ID", str(pm_id))),
        "projectManager": int(os.getenv("TEST_PROJECT_MANAGER_ID", str(pm_id))),
        "principalSponsor": int(os.getenv("TEST_PROJECT_SPONSOR_ID", str(ps_id))),
        "leadBusinessAnalyst": int(os.getenv("TEST_PROJECT_LBA_ID", str(lba_id))),
        "startDate": str(today),
        "endDate": str(today + timedelta(days=9)),
        "sowStartDate": str(today + timedelta(days=1)),
        "sowEndDate": str(today + timedelta(days=8)),
        "commercialSummary": f"Created by API automation on {today}",
    }

    create_res = client.create_project(payload)
    create_body = create_res.json()
    create_text = create_res.text().lower()
    assert create_res.status in (200, 201), create_res.text()
    assert "created" in create_text or (isinstance(create_body, dict) and create_body.get("statusCode") in (200, 201)), create_res.text()

    list_res = client.list_projects()
    items = _extract_items(list_res.json())
    names = [it.get("projectName") for it in items if isinstance(it, dict)]
    assert project_name in names, f"Created project not found in list. Expected={project_name}, sample={names[:5]}"
