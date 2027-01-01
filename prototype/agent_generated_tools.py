"""Agent-authored deterministic reference tools for the synthetic CRM task.

These artifacts were authored by Codex from the task goal and observed schema.
They are not emitted by an autonomous synthesis pipeline or an external LLM API.
"""
from __future__ import annotations

from typing import Any

from prototype.adapt_synthetic import ContractError, FakeWebApp


def _execute_create_customer(app: FakeWebApp, payload: dict[str, Any], *,
                             expected_schema: dict[str, Any], identifier_key: str) -> dict[str, str]:
    if app.schema() != expected_schema:
        raise ContractError("generated tool contract mismatch; no action executed")
    required = {identifier_key, "status"}
    if set(payload) != required:
        raise ContractError("payload keys do not match generated tool contract")
    if not isinstance(payload[identifier_key], str) or not isinstance(payload["status"], str):
        raise ContractError("generated tool accepts string values only")
    return app.create_record(identifier_key, payload[identifier_key], payload["status"])


def create_customer_v1(app: FakeWebApp, payload: dict[str, Any]) -> dict[str, str]:
    """Create one customer using the v1 customer_id/status contract."""
    return _execute_create_customer(
        app, payload, expected_schema={"version": 1, "fields": ["customer_id", "status"]},
        identifier_key="customer_id",
    )


def create_customer_v2(app: FakeWebApp, payload: dict[str, Any]) -> dict[str, str]:
    """Create one customer using the v2 account_id/status contract."""
    return _execute_create_customer(
        app, payload, expected_schema={"version": 2, "fields": ["account_id", "status"]},
        identifier_key="account_id",
    )


GENERATED_IMPLEMENTATIONS = {
    "codex_create_customer_v1": create_customer_v1,
    "codex_create_customer_v2": create_customer_v2,
}
