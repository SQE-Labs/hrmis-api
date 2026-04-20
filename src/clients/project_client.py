"""Client for Project TeamFlow endpoints."""

import os
from playwright.sync_api import APIRequestContext, APIResponse

from .base_client import BaseClient
from src.endpoints.project import (
    PROJECT,
    PROJECT_LIST,
    PROJECT_PM_LIST,
    PROJECT_PS_LIST,
    PROJECT_LBA_LIST,
)


def _p(path: str) -> str:
    prefix = os.getenv("API_PREFIX", "HRMBackendTest").strip("/")
    return f"/{prefix}/{path.lstrip('/')}"


class ProjectClient(BaseClient):
    def __init__(self, ctx: APIRequestContext):
        super().__init__(ctx)

    def create_project(self, payload: dict) -> APIResponse:
        return self.post(_p(PROJECT), data=payload, expected=(200, 201))

    def list_projects(self) -> APIResponse:
        return self.get(_p(PROJECT_LIST), expected=(200,))

    def list_project_managers(self) -> APIResponse:
        return self.get(_p(PROJECT_PM_LIST), expected=(200,))

    def list_principal_sponsors(self) -> APIResponse:
        return self.get(_p(PROJECT_PS_LIST), expected=(200,))

    def list_lead_business_analysts(self) -> APIResponse:
        return self.get(_p(PROJECT_LBA_LIST), expected=(200,))
