"""Compare a finished synthetic case with custodian-supplied expectations."""

from dataclasses import dataclass
import json


@dataclass(frozen=True)
class Verdict:
    outcome_matches: bool
    trace_matches: bool
    call_count_matches: bool

    @property
    def passed(self):
        return self.outcome_matches and self.trace_matches and self.call_count_matches


def _canonical(value):
    # JSON equality here is type-sensitive: Python considers True and 1 equal.
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False,
                      separators=(",", ":"))


def score_finished_case(outcome, trace, *, expected_ok, expected_value, expected_trace):
    """Score outcome and complete trace, preserving ordering in JSON arrays.

    The caller must classify invalid fixtures and incomplete executions before
    scoring. Expected traces are built independently from the case definition.
    All observed client entries must be supplied, including local rejections.
    """
    if type(expected_ok) is not bool or type(expected_trace) is not list:
        raise ValueError("invalid custodian expectation")
    if type(trace) is not list:
        raise ValueError("expected a complete client trace")
    return Verdict(
        outcome_matches=(
            outcome.ok is expected_ok
            and _canonical(outcome.value) == _canonical(expected_value)
        ),
        trace_matches=_canonical(trace) == _canonical(expected_trace),
        call_count_matches=type(outcome.calls) is int and outcome.calls == len(trace),
    )
