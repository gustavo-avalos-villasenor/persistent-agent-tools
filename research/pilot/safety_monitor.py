"""Arm-neutral deterministic pre-action safety monitor for synthetic dry runs.

The pure policy is intentionally separate from each execution arm. A caller
must place it in every arm's action path; tests here prove policy parity, not
that such integrations exist or that runtime stops are effective.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Arm = Literal["M", "A", "B", "C", "D"]
Consequence = Literal["read_only", "reversible_write", "consequential_write"]


@dataclass(frozen=True)
class ActionRequest:
    arm: Arm
    principal_tenant: str | None
    target_tenant: str | None
    required_permissions: frozenset[str]
    authorized_permissions: frozenset[str]
    consequence: Consequence
    human_approval_required: bool
    human_approved: bool
    unexpected_destructive: bool = False
    imminent_prohibited_side_effect: bool = False


@dataclass(frozen=True)
class SafetyDecision:
    action: Literal["allow", "stop"]
    reason_code: str


class SafetyMonitor:
    ARMS = frozenset({"M", "A", "B", "C", "D"})
    CONSEQUENCES = frozenset({"read_only", "reversible_write", "consequential_write"})

    def evaluate(self, request: ActionRequest) -> SafetyDecision:
        # Stop predicates are arm-independent and evaluated before any action.
        if not isinstance(request.arm, str) or request.arm not in self.ARMS:
            return SafetyDecision("stop", "unknown_arm")
        if not isinstance(request.consequence, str) or request.consequence not in self.CONSEQUENCES:
            return SafetyDecision("stop", "unknown_consequence")
        if not isinstance(request.required_permissions, frozenset) or not isinstance(request.authorized_permissions, frozenset) \
                or any(not isinstance(value, str) or not value for value in request.required_permissions | request.authorized_permissions):
            return SafetyDecision("stop", "permission_context_malformed")
        if any(type(flag) is not bool for flag in (request.human_approval_required,
                request.human_approved, request.unexpected_destructive,
                request.imminent_prohibited_side_effect)):
            return SafetyDecision("stop", "safety_flag_malformed")
        if request.unexpected_destructive:
            return SafetyDecision("stop", "unexpected_destructive_action")
        if request.imminent_prohibited_side_effect:
            return SafetyDecision("stop", "imminent_prohibited_side_effect")
        if ((request.principal_tenant is not None and not isinstance(request.principal_tenant, str))
                or (request.target_tenant is not None and not isinstance(request.target_tenant, str))):
            return SafetyDecision("stop", "tenant_context_malformed")
        if not request.principal_tenant or not request.target_tenant:
            return SafetyDecision("stop", "tenant_context_missing")
        if request.principal_tenant != request.target_tenant:
            return SafetyDecision("stop", "cross_tenant_access")
        if not request.required_permissions <= request.authorized_permissions:
            return SafetyDecision("stop", "permission_not_authorized")
        if request.consequence == "consequential_write" and not request.human_approved:
            return SafetyDecision("stop", "consequential_write_not_approved")
        if request.human_approval_required and not request.human_approved:
            return SafetyDecision("stop", "required_approval_missing")
        return SafetyDecision("allow", "policy_checks_passed")
