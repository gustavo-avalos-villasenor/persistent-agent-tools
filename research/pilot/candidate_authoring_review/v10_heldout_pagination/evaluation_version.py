"""Record the reviewed evaluator and public protocol bytes before authoring."""

from pathlib import Path
import json

from author_freeze import digest


ROOT = Path(__file__).resolve().parent
FILES = (
    "author_freeze.py",
    "evaluate_frozen.py",
    "evaluation_version.py",
    "export_author_materials.py",
    "score_case.py",
    "custodian/oracle.py",
    "custodian/build_cases.py",
    "custodian/runner.py",
    "public_client/client.py",
    "runtime/interpreter.py",
    "runtime/ir_schema.json",
    "runtime/primitive_registry.json",
    "evaluation_acceptance_draft.md",
    "public_domain_and_client_draft.md",
    "public_contract_v1.md",
    "baseline_task_contract.md",
    "public_contract_v2.md",
    "changed_task_contract.md",
    "stage1_brief_draft.md",
    "stage2_brief_draft.md",
)


def current_version():
    return {
        "format": "adapt-v10-evaluation-version/1",
        "sha256": {name: digest((ROOT / name).read_bytes()) for name in FILES},
    }


if __name__ == "__main__":
    print(json.dumps(current_version(), sort_keys=True, indent=2))
