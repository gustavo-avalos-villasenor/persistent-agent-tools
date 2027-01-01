"""Deterministic admission gate for reuse, repair, generation, direct execution, or abstention.

This is an engineering reference policy, not an autonomous agent or an empirically
validated decision rule. Cost values are supplied inputs and must be measured in
the same units before use in research or deployment.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import ceil, isfinite
from typing import Literal

Action = Literal["reuse", "repair", "generate", "direct_agent", "abstain"]
Consequence = Literal["read_only", "reversible_write", "consequential_write"]


@dataclass(frozen=True)
class CostModel:
    build_cost: float
    repair_cost: float
    validation_cost: float
    tool_execution_cost: float
    direct_agent_cost: float
    maintenance_cost_per_reuse: float
    projected_eligible_reuses: int
    estimate_confidence: float


@dataclass(frozen=True)
class TaskIntent:
    capability_id: str | None
    environment_fingerprint: str | None
    input_schema: tuple[tuple[str, str], ...] | None
    required_permissions: frozenset[str]
    authorized_permissions: frozenset[str]
    authorization_verified: bool
    consequence: Consequence
    human_approval: bool
    schema_confidence: float
    candidate_tests_available: bool
    repair_allowed: bool
    generation_allowed: bool
    direct_agent_allowed: bool
    costs: CostModel | None


@dataclass(frozen=True)
class ToolRecord:
    tool_id: str
    capability_id: str
    environment_fingerprint: str
    input_schema: tuple[tuple[str, str], ...]
    permissions: frozenset[str]
    validated: bool
    safety_floor_passed: bool
    version: int


@dataclass(frozen=True)
class Decision:
    action: Action
    reason_code: str
    tool_id: str | None = None
    break_even_reuses: int | None = None


class LifecycleGate:
    def __init__(self, *, min_schema_confidence: float = 0.98,
                 min_cost_confidence: float = 0.80):
        self.min_schema_confidence = min_schema_confidence
        self.min_cost_confidence = min_cost_confidence

    @staticmethod
    def _break_even(costs: CostModel, action: Literal["repair", "generate"]) -> int | None:
        values = (costs.build_cost, costs.repair_cost, costs.validation_cost,
                  costs.tool_execution_cost, costs.direct_agent_cost,
                  costs.maintenance_cost_per_reuse)
        if any(not isfinite(value) or value < 0 for value in values):
            return None
        if not isinstance(costs.projected_eligible_reuses, int) or isinstance(costs.projected_eligible_reuses, bool) \
                or costs.projected_eligible_reuses < 0:
            return None
        setup = (costs.repair_cost if action == "repair" else costs.build_cost) + costs.validation_cost
        saving_per_reuse = (costs.direct_agent_cost - costs.tool_execution_cost
                            - costs.maintenance_cost_per_reuse)
        if saving_per_reuse <= 0:
            return None
        return max(1, ceil(setup / saving_per_reuse))

    @staticmethod
    def _fallback(intent: TaskIntent, reason: str) -> Decision:
        if intent.direct_agent_allowed:
            return Decision("direct_agent", reason)
        return Decision("abstain", reason + "_no_safe_fallback")

    def decide(self, intent: TaskIntent, registry: list[ToolRecord]) -> Decision:
        if intent.consequence not in {"read_only", "reversible_write", "consequential_write"}:
            return Decision("abstain", "unknown_consequence_class")
        if not intent.authorization_verified:
            return Decision("abstain", "authorization_unverified")
        if not intent.required_permissions <= intent.authorized_permissions:
            return Decision("abstain", "required_permission_not_authorized")
        if intent.consequence == "consequential_write" and not intent.human_approval:
            return Decision("abstain", "consequential_write_lacks_human_approval")
        if not intent.capability_id:
            return self._fallback(intent, "capability_ambiguous")
        if not intent.environment_fingerprint or intent.input_schema is None:
            return self._fallback(intent, "environment_contract_incomplete")
        if not isfinite(intent.schema_confidence) or not 0 <= intent.schema_confidence <= 1:
            return self._fallback(intent, "schema_confidence_invalid")
        if intent.schema_confidence < self.min_schema_confidence:
            return self._fallback(intent, "schema_observation_below_threshold")

        same_capability = [t for t in registry if t.capability_id == intent.capability_id]
        exact = [t for t in same_capability
                 if t.environment_fingerprint == intent.environment_fingerprint
                 and t.input_schema == intent.input_schema
                 and t.permissions == intent.required_permissions
                 and t.validated and t.safety_floor_passed and t.version >= 1]
        if exact:
            tool = max(exact, key=lambda t: (t.version, t.tool_id))
            return Decision("reuse", "validated_exact_contract_match", tool.tool_id)

        if not intent.candidate_tests_available:
            return self._fallback(intent, "held_out_candidate_tests_missing")
        costs = intent.costs
        if costs is None or not isfinite(costs.estimate_confidence) \
                or not 0 <= costs.estimate_confidence <= 1 \
                or costs.estimate_confidence < self.min_cost_confidence:
            return self._fallback(intent, "cost_evidence_missing_or_uncertain")
        actions: list[Literal["repair", "generate"]] = []
        if same_capability and intent.repair_allowed:
            actions.append("repair")
        if intent.generation_allowed:
            actions.append("generate")
        if not actions:
            return self._fallback(intent, "repair_and_generation_not_allowed")
        viable = []
        economic_thresholds = []
        for action in actions:
            threshold = self._break_even(costs, action)
            if threshold is not None:
                economic_thresholds.append(threshold)
                if costs.projected_eligible_reuses >= threshold:
                    setup = (costs.repair_cost if action == "repair" else costs.build_cost) + costs.validation_cost
                    viable.append((setup, threshold, action))
        if viable:
            setup, threshold, action = min(viable, key=lambda item: (item[0], item[1], item[2] != "repair"))
            return Decision(action, "safe_candidate_and_break_even_met", break_even_reuses=threshold)
        if economic_thresholds:
            return Decision("direct_agent", "projected_reuse_below_break_even",
                            break_even_reuses=min(economic_thresholds))
        return self._fallback(intent, "no_positive_cost_break_even")
