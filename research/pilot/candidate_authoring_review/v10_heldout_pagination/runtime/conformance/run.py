"""Public synthetic interpreter conformance. Run with python3 -B."""
from copy import deepcopy
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from interpreter import ClientResult, Fault, decode_json, execute, schema


class ScriptedClient:
    def __init__(self, script):
        self.script = script
        self.calls = []

    def call(self, operation, args):
        self.calls.append((operation, deepcopy(args)))
        index = len(self.calls) - 1
        if index >= len(self.script):
            return ClientResult(False, "UNEXPECTED_CALL")
        entry = self.script[index]
        if entry.get("exception"):
            raise RuntimeError("synthetic internal detail")
        return ClientResult(entry["ok"], entry["value"])


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def same(left, right):
    return json.dumps(left, sort_keys=True, ensure_ascii=True) == json.dumps(
        right, sort_keys=True, ensure_ascii=True
    )


def check(label, fixture, *, observed=None, **limits):
    plan = fixture["plan"]
    client = ScriptedClient(fixture["script"])
    outcome = asdict(execute(
        plan, fixture["inputs"], task_id=plan["task_id"],
        contract_id=observed if observed is not None else plan["contract_id"],
        operations=fixture["operations"], client=client, **limits,
    ))
    steps = outcome.pop("steps")
    expected = fixture["expected"]
    expected_trace = [(row["operation"], row["args"])
                      for row in fixture["script"][:expected["calls"]]]
    require(same(outcome, expected) and same(client.calls, expected_trace),
            (label, outcome, expected, client.calls, expected_trace))
    print(f"PASS {label}: {outcome['calls']} calls, {steps} steps, "
          f"{'success' if outcome['ok'] else outcome['value']}")
    return 1


def failure(fixture, code, calls):
    fixture["expected"] = dict(ok=False, value=code, calls=calls)
    return fixture


def archive_chain(fixture, pages, terminal):
    for i in range(pages):
        fixture["script"].append({
            "operation": "archive.scan",
            "args": {"section": "maps", "batch": 2, "token": str(i) if i else None},
            "ok": True,
            "value": {"shelves": [], "paging": {
                "bookmark": None if terminal and i == pages - 1 else str(i + 1)
            }},
        })


def main():
    for path in sorted([ROOT / name for name in
                        ("interpreter.py", "ir_schema.json", "primitive_registry.json")]
                       + list(HERE.glob("*.json")) + [Path(__file__).resolve()]):
        print("sha256", sha256(path.read_bytes()).hexdigest(), path.relative_to(ROOT))
    grammar = json.loads((ROOT / "ir_schema.json").read_bytes())
    require(grammar == schema(), "schema drift")
    registry = json.loads((ROOT / "primitive_registry.json").read_bytes())
    for definition, group, tag in (("expression", "expressions", "expr"),
                                   ("instruction", "instructions", "op")):
        fields = {}
        for rule in grammar["$defs"][definition]["oneOf"]:
            properties = rule["properties"]
            fields[properties[tag]["const"]] = set(properties) - {tag}
        require(fields == {name: set(entry["input"])
                           for name, entry in registry[group].items()}, "registry drift")
    examples = {path.stem: decode_json(path.read_bytes()) for path in HERE.glob("*.json")}
    count = sum(check(name, examples[name]) for name in sorted(examples))
    original = examples["archive"]

    # Same plan structure and request trace. Change only envelope paths and contract ID.
    repaired = deepcopy(original)
    repaired["plan"]["contract_id"] = "archive.2"
    body = repaired["plan"]["body"][0]["body"]
    body[2]["pointer"] = "/collection/rows"
    body[4]["pointer"] = "/continuation"
    for exchange in repaired["script"]:
        old = exchange["value"]
        exchange["value"] = {"collection": {"rows": old["shelves"]},
                             "continuation": old["paging"]["bookmark"]}
    count += check("stale contract", failure(deepcopy(original), "IDENTITY_MISMATCH", 0),
                   observed="archive.2")
    count += check("changed envelope", repaired, observed="archive.2")
    count += check("old pointers against changed envelope",
                   failure({**repaired, "plan": original["plan"]}, "MALFORMED_PAGE", 1))

    invalid = [
        ("unknown operation", {"op": "call", "operation": "archive.other", "args": {},
                               "into": "reply"}, "UNKNOWN_OPERATION"),
        ("unknown instruction", {"op": "unknown"}, "INVALID_PLAN"),
        ("unknown expression", {"op": "emit", "value": {"expr": "unknown"}}, "INVALID_PLAN"),
        ("unknown field", {"op": "fail", "code": "STOP", "headers": {}}, "INVALID_PLAN"),
        ("malformed pointer", {"op": "lookup", "value": {"expr": "const", "value": {}},
                               "pointer": "/bad~2", "type": "object", "into": "field"},
         "INVALID_PLAN"),
        ("unknown type", {"op": "lookup", "value": {"expr": "const", "value": {}},
                          "pointer": "", "type": "number", "into": "field"}, "INVALID_PLAN"),
        ("incompatible operand", {"op": "emit", "value": {"expr": "length",
                                  "list": {"expr": "const", "value": True}}}, "INVALID_TYPES"),
        ("incompatible argument", {"op": "call", "operation": "archive.scan", "into": "reply",
                                   "args": {name: {"expr": "const", "value": value}
                                            for name, value in {
                                                "section": "maps", "batch": True, "token": None
                                            }.items()}}, "INVALID_ARGUMENTS"),
    ]
    for label, instruction, code in invalid:
        trial = deepcopy(original)
        # An unreachable instruction after emit must still be checked.
        trial["plan"]["body"].append(instruction)
        count += check(label, failure(trial, code, 0))

    trial = deepcopy(original)
    trial["plan"]["body"][0]["body"][1]["error"].append(invalid[0][1])
    count += check("unknown operation in error branch", failure(trial, "UNKNOWN_OPERATION", 0))
    trial = deepcopy(original)
    trial["plan"]["body"][0]["body"][0]["args"]["destination"] = {
        "expr": "const", "value": "synthetic-destination"
    }
    count += check("unexpected capability argument", failure(trial, "INVALID_ARGUMENTS", 0))
    trial = deepcopy(examples["workshop"])
    trial["plan"]["body"][2]["pointer"] = "/bin~1west/~0spares/00"
    count += check("noncanonical array index", failure(trial, "MALFORMED_BIN", 1))
    trial["plan"]["body"][2]["pointer"] = "/bin~1west/~0spares/8"
    count += check("out of range array index", failure(trial, "MALFORMED_BIN", 1))
    trial = deepcopy(original)
    trial["inputs"]["batch"] = True
    count += check("wrong input type", failure(trial, "INVALID_INPUTS", 0))
    trial = deepcopy(original)
    trial["script"][1]["value"]["paging"]["bookmark"] = ""
    count += check("repeated cursor", failure(trial, "CURSOR_CYCLE", 2))
    trial = deepcopy(original)
    trial["script"][1]["value"]["paging"]["bookmark"] = False
    count += check("wrong cursor type", failure(trial, "MALFORMED_PAGE", 2))
    trial = deepcopy(original)
    trial["script"][1].update(ok=False, value="TEMPORARY")
    count += check("typed error after accumulation", failure(trial, "ARCHIVE_ERROR", 2))
    trial["script"][1]["exception"] = True
    count += check("client exception after accumulation", failure(trial, "ARCHIVE_ERROR", 2))
    count += check("step budget", failure(deepcopy(original), "STEP_BUDGET", 1), step_limit=10)
    trial = deepcopy(original)
    trial["plan"]["body"] = [{
        "op": "repeat_until", "max_iterations": 10_000, "body": [],
        "until": {"expr": "const", "value": False}, "exhausted": []
    }]
    count += check("default global step cap", failure(trial, "STEP_BUDGET", 0))
    trial = deepcopy(original)
    trial["plan"]["body"][0]["max_iterations"] = 1
    count += check("loop budget", failure(trial, "LOOP_LIMIT", 1))

    trial = deepcopy(original)
    trial["script"].clear()
    archive_chain(trial, 10, terminal=True)
    trial["expected"] = dict(ok=True, value=dict(shelves=[], total=0, scans=10), calls=10)
    count += check("terminal at tenth call", trial)
    trial["script"][-1]["value"]["paging"]["bookmark"] = "10"
    count += check("hard API cap and typed branch", failure(trial, "REQUEST_LIMIT", 10))
    trial["plan"]["body"][0]["body"][1]["error"] = [
        {"op": "emit", "value": {"expr": "const", "value": {}}}
    ]
    count += check("budget cannot emit success", failure(trial, "API_BUDGET", 10))

    for label, raw in [("duplicate key", b'{"a":1,"a":2}'), ("nonfinite", b'NaN'),
                       ("float", b'1.0'), ("invalid UTF-8", b'"\xff"')]:
        try:
            decode_json(raw)
        except Fault as error:
            require(str(error) == "INVALID_JSON", label)
        else:
            raise AssertionError(label)
        print(f"PASS decoder {label}")
        count += 1
    print(f"{count} interpreter conformance checks passed")


if __name__ == "__main__":
    main()
