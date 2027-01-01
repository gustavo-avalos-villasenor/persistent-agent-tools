"""Evaluate a bounded JSON plan using only a host-supplied capability."""
import json
import re
from dataclasses import dataclass

IR_VERSION = "adapt-plan/1"
MAX_STEPS = 10_000
MAX_CALLS = 10
MAX_ITEMS = 1_000
MAX_NODES = 20_000
MAX_TEXT = 8_192
MAX_TOTAL_TEXT = 262_144
MAX_DEPTH = 48
MAX_INT = 2**53 - 1
NAME = r"^[A-Za-z][A-Za-z0-9_.-]{0,63}(?![\s\S])"
CODE = r"^[A-Z][A-Z0-9_]{0,63}(?![\s\S])"
POINTER = r"^(?:/(?:[^~/]|~[01])*)*(?![\s\S])"
INDEX = r"(?:0|[1-9][0-9]*)"
TYPES = ("json", "null", "boolean", "integer", "string", "array", "object",
         "string_or_null")
SCALARS = ("boolean", "integer", "string")


def ref(name):
    return {"$ref": "#/$defs/" + name}


def record(**fields):
    return {"type": "object", "properties": fields, "required": list(fields),
            "additionalProperties": False}


def array(items, minimum=0):
    return {"type": "array", "items": items, "minItems": minimum,
            "maxItems": MAX_ITEMS}


def mapping(values, names=NAME):
    return {"type": "object", "propertyNames": {"type": "string", "pattern": names},
            "additionalProperties": values, "maxProperties": MAX_ITEMS}


def integer(low, high):
    return {"type": "integer", "minimum": low, "maximum": high}


def string(pattern):
    return {"type": "string", "pattern": pattern, "maxLength": MAX_TEXT}


def variants(tag, forms):
    return {"oneOf": [record(**{tag: {"const": kind}}, **fields)
                      for kind, fields in forms.items()]}


def schema():
    """Single grammar for the exported schema and runtime structural validation."""
    name, code, expr, block = string(NAME), string(CODE), ref("expression"), ref("block")
    kind = {"enum": list(TYPES)}
    defs = {
        "json": {"oneOf": [
            {"type": "null"}, {"type": "boolean"}, integer(-MAX_INT, MAX_INT),
            {"type": "string", "maxLength": MAX_TEXT}, array(ref("json")),
            mapping(ref("json"), r"^[\s\S]*$"),
        ]},
        "expression": variants("expr", {
            "const": {"value": ref("json")},
            "input": {"name": name},
            "state": {"name": name},
            "array": {"items": array(expr)},
            "object": {"fields": mapping(expr, r"^[\s\S]*$")},
            "append": {"list": expr, "value": expr},
            "extend": {"list": expr, "items": expr},
            "contains": {"list": expr, "value": expr},
            "length": {"list": expr},
            "project": {"list": expr, "fields": mapping(kind, r"^[\s\S]*$")},
            "sort": {"list": expr, "keys": array(record(
                field={"type": "string", "maxLength": MAX_TEXT},
                type={"enum": list(SCALARS)}, direction={"enum": ["asc", "desc"]}
            ), 1)},
            "is_null": {"value": expr},
            "equal": {"left": expr, "right": expr},
            "increment": {"value": expr, "max": integer(-MAX_INT, MAX_INT)},
        }),
        "instruction": variants("op", {
            "set": {"name": name, "value": expr},
            "call": {"operation": name, "args": mapping(expr), "into": name},
            "lookup": {"value": expr, "pointer": string(POINTER),
                       "type": kind, "into": name},
            "branch_result": {"result": name, "bind": name, "ok": block, "error": block},
            "if": {"condition": expr, "then": block, "else": block},
            "repeat_until": {"max_iterations": integer(1, MAX_STEPS),
                             "body": block, "until": expr, "exhausted": block},
            "fail": {"code": code},
            "emit": {"value": expr},
        }),
        "block": array(ref("instruction")),
    }
    root = record(
        ir_version={"const": IR_VERSION}, task_id=name, contract_id=name,
        inputs=mapping(kind), state=mapping(record(type=kind, initial=ref("json"))),
        results=array(name), body=array(ref("instruction"), 1),
    )
    return {"$schema": "https://json-schema.org/draft/2020-12/schema",
            "title": "ADAPT generic plan IR v1", **root, "$defs": defs}


class Fault(Exception):
    """A stable runtime rejection without raw data or exception text."""


@dataclass(frozen=True)
class ClientResult:
    ok: bool
    value: object  # Success JSON or a stable error code.


@dataclass(frozen=True)
class Outcome:
    ok: bool
    value: object  # Success JSON or a stable error code.
    steps: int
    calls: int


def _copy_json(value):
    """Snapshot plain JSON, bounding its expanded size, including aliases."""
    nodes = chars = 0

    def visit(item, depth):
        nonlocal nodes, chars
        nodes += 1
        if nodes > MAX_NODES or depth > MAX_DEPTH:
            raise Fault("VALUE_LIMIT")
        kind = type(item)
        if item is None or kind is bool:
            return item
        if kind is int and -MAX_INT <= item <= MAX_INT:
            return item
        if kind is str:
            chars += len(item)
            if len(item) > MAX_TEXT or chars > MAX_TOTAL_TEXT:
                raise Fault("VALUE_LIMIT")
            return item
        if kind in (list, dict):
            if len(item) > MAX_ITEMS:
                raise Fault("VALUE_LIMIT")
            if kind is list:
                return [visit(part, depth + 1) for part in item]
            result = {}
            for key, part in item.items():
                if type(key) is not str:
                    raise Fault("INVALID_JSON")
                result[visit(key, depth + 1)] = visit(part, depth + 1)
            return result
        raise Fault("INVALID_JSON")

    return visit(value, 0)


def decode_json(raw):
    """Decode bounded UTF-8 bytes, rejecting duplicate keys and non-IR numbers."""
    if type(raw) is not bytes or len(raw) > 1_048_576:
        raise Fault("INVALID_JSON")

    def pairs(entries):
        result = {}
        for key, value in entries:
            if key in result:
                raise Fault("INVALID_JSON")
            result[key] = value
        return result

    def reject_number(_):
        raise Fault("INVALID_JSON")

    def parse_int(token):
        if len(token) > 17:
            raise Fault("INVALID_JSON")
        return int(token)

    try:
        document = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                              parse_float=reject_number, parse_constant=reject_number,
                              parse_int=parse_int)
    except (ValueError, RecursionError):
        raise Fault("INVALID_JSON") from None
    return _copy_json(document)


def _fits(value, kind):
    if kind == "json":
        return True  # All incoming and computed values have passed the JSON boundary.
    if kind == "string_or_null":
        return value is None or type(value) is str
    return type(value) is _JSON_TYPES[kind]


_JSON_TYPES = {"null": type(None), "boolean": bool, "integer": int,
               "string": str, "array": list, "object": dict}


def _matches(value, rule, defs):
    """Validate the closed subset used by schema(); values are already plain JSON."""
    if "$ref" in rule:
        return _matches(value, defs[rule["$ref"].split("/")[-1]], defs)
    if "oneOf" in rule:
        return sum(_matches(value, choice, defs) for choice in rule["oneOf"]) == 1
    if "const" in rule:
        return type(value) is type(rule["const"]) and value == rule["const"]
    if "enum" in rule:
        return type(value) is str and value in rule["enum"]
    if not _fits(value, rule["type"]):
        return False
    if type(value) is dict:
        if "properties" in rule:
            return value.keys() == rule["properties"].keys() and all(
                _matches(value[key], subrule, defs)
                for key, subrule in rule["properties"].items()
            )
        return len(value) <= rule["maxProperties"] and all(
            _matches(key, rule["propertyNames"], defs)
            and _matches(part, rule["additionalProperties"], defs)
            for key, part in value.items()
        )
    if type(value) is list:
        return rule["minItems"] <= len(value) <= rule["maxItems"] and all(
            _matches(part, rule["items"], defs) for part in value
        )
    if type(value) is str:
        return len(value) <= rule.get("maxLength", MAX_TEXT) and (
            "pattern" not in rule or re.fullmatch(rule["pattern"], value) is not None
        )
    if type(value) is int:
        return rule["minimum"] <= value <= rule["maximum"]
    return True


def _require(value, kind, code="TYPE_ERROR"):
    if not _fits(value, kind):
        raise Fault(code)
    return value


def _read_array(current, token):
    if re.fullmatch(INDEX, token) is None:
        raise Fault("POINTER_TYPE")
    if len(token) > len(str(MAX_ITEMS)) or int(token) >= len(current):
        raise Fault("POINTER_MISSING")
    return current[int(token)]


def _lookup(current, pointer):
    for raw in pointer.split("/")[1:]:
        token = raw.replace("~1", "/").replace("~0", "~")
        if type(current) is dict:
            if token not in current:
                raise Fault("POINTER_MISSING")
            current = current[token]
        elif type(current) is list:
            current = _read_array(current, token)
        else:
            raise Fault("POINTER_TYPE")
    return current


def _equal(left, right):
    if type(left) is not type(right):
        return False
    if type(left) is list:
        return len(left) == len(right) and all(_equal(a, b) for a, b in zip(left, right))
    if type(left) is dict:
        return left.keys() == right.keys() and all(_equal(left[k], right[k]) for k in left)
    return left == right


def _project(rows, fields):
    result = []
    for row in rows:
        _require(row, "object")
        projected = {}
        for field, kind in fields.items():
            if field not in row:
                raise Fault("FIELD_MISSING")
            projected[field] = _require(row[field], kind)
        result.append(projected)
    return result


def _sort(rows, keys):
    decorated = []
    for row in rows:
        _require(row, "object")
        values = []
        for key in keys:
            field = key["field"]
            if field not in row:
                raise Fault("FIELD_MISSING")
            values.append(_require(row[field], key["type"]))
        decorated.append((row, values))
    for index in reversed(range(len(keys))):
        decorated.sort(key=lambda entry: entry[1][index],
                       reverse=keys[index]["direction"] == "desc")
    return [row for row, _ in decorated]


def _preflight(plan, operations):
    """Check every branch, including code after a terminal instruction."""
    states = plan["state"]
    results = set(plan["results"])
    if len(results) != len(plan["results"]):
        raise Fault("DUPLICATE_RESULT_SLOT")
    for state in states.values():
        _require(state["initial"], state["type"], "INVALID_STATE")

    def expression(node, expected="json", code="INVALID_TYPES"):
        kind = node["expr"]
        if kind in ("input", "state"):
            symbols = plan["inputs"] if kind == "input" else states
            if node["name"] not in symbols:
                raise Fault("UNKNOWN_SYMBOL")
        if not _possible_types(node, plan) & _type_set(expected):
            raise Fault(code)
        if kind in ("const", "input", "state"):
            return
        if kind == "array":
            children = node["items"]
        elif kind == "object":
            children = node["fields"].values()
        else:
            if "list" in node:
                expression(node["list"], "array")
            if kind == "extend":
                expression(node["items"], "array")
            for key in ("value", "left", "right"):
                if key in node:
                    expression(node[key], "integer" if kind == "increment" else "json")
            return
        for child in children:
            expression(child)

    def block(instructions):
        for node in instructions:
            op = node["op"]
            if op in ("set", "branch_result"):
                if node["name" if op == "set" else "bind"] not in states:
                    raise Fault("UNKNOWN_SYMBOL")
            if op in ("call", "lookup", "branch_result"):
                if node["result" if op == "branch_result" else "into"] not in results:
                    raise Fault("UNKNOWN_SYMBOL")
            if op == "call":
                if node["operation"] not in operations:
                    raise Fault("UNKNOWN_OPERATION")
                signature = operations[node["operation"]]
                if node["args"].keys() != signature.keys():
                    raise Fault("INVALID_ARGUMENTS")
                for name, argument in node["args"].items():
                    expression(argument, signature[name], "INVALID_ARGUMENTS")
            for key in ("value", "condition", "until"):
                if key in node:
                    expected = "boolean" if key in ("condition", "until") else "json"
                    if op == "set":
                        expected = states[node["name"]]["type"]
                    expression(node[key], expected)
            for key in ("ok", "error", "then", "else", "body", "exhausted"):
                if key in node:
                    block(node[key])

    block(plan["body"])


def _type_set(kind):
    if kind == "json":
        return set(_JSON_TYPES)
    if kind == "string_or_null":
        return {"string", "null"}
    return {kind}


def _possible_types(node, plan):
    kind = node["expr"]
    if kind == "const":
        return {name for name in _JSON_TYPES if _fits(node["value"], name)}
    if kind == "input":
        return _type_set(plan["inputs"][node["name"]])
    if kind == "state":
        return _type_set(plan["state"][node["name"]]["type"])
    if kind == "object":
        return {"object"}
    if kind in ("contains", "is_null", "equal"):
        return {"boolean"}
    if kind in ("length", "increment"):
        return {"integer"}
    return {"array"}


class _Machine:
    def __init__(self, plan, inputs, operations, client, step_limit, call_limit):
        self.plan = plan
        self.inputs = inputs
        self.operations = operations
        self.client = client
        self.step_limit = step_limit
        self.call_limit = call_limit
        self.steps = self.calls = 0
        self.call_limit_hit = False
        self.state = {name: spec["initial"] for name, spec in plan["state"].items()}
        self.results = {}
        self.outcome = None

    def tick(self):
        if self.steps >= self.step_limit:
            raise Fault("STEP_BUDGET")
        self.steps += 1

    def expression(self, node):
        self.tick()
        kind = node["expr"]
        evaluate = self.expression
        if kind == "const":
            return node["value"]
        if kind == "input":
            return self.inputs[node["name"]]
        if kind == "state":
            return self.state[node["name"]]
        if kind == "array":
            return _copy_json([evaluate(item) for item in node["items"]])
        if kind == "object":
            return _copy_json({key: evaluate(item) for key, item in node["fields"].items()})
        if kind == "is_null":
            return evaluate(node["value"]) is None
        if kind == "equal":
            return _equal(evaluate(node["left"]), evaluate(node["right"]))
        if kind == "increment":
            value = _require(evaluate(node["value"]), "integer")
            if value >= node["max"]:
                raise Fault("INTEGER_BOUND")
            return value + 1
        values = _require(evaluate(node["list"]), "array")
        if kind == "length":
            return len(values)
        if kind == "append":
            return _copy_json([*values, evaluate(node["value"])])
        if kind == "extend":
            return _copy_json(values + _require(evaluate(node["items"]), "array"))
        if kind == "contains":
            needle = evaluate(node["value"])
            return any(_equal(item, needle) for item in values)
        if kind == "project":
            return _copy_json(_project(values, node["fields"]))
        return _sort(values, node["keys"])

    def call(self, node):
        if self.calls >= self.call_limit:
            self.call_limit_hit = True
            return ClientResult(False, "API_BUDGET")
        operation = node["operation"]
        args = {key: _require(self.expression(node["args"][key]), kind, "INVALID_ARGUMENTS")
                for key, kind in sorted(self.operations[operation].items())}
        args = _copy_json(args)
        self.calls += 1
        try:
            result = self.client.call(operation, args)
        except Exception:
            return ClientResult(False, "CLIENT_EXCEPTION")
        if type(result) is not ClientResult or type(result.ok) is not bool:
            return ClientResult(False, "CLIENT_PROTOCOL")
        if not result.ok:
            if (type(result.value) is str and len(result.value) <= 64
                    and re.fullmatch(CODE, result.value)):
                return result
            return ClientResult(False, "CLIENT_PROTOCOL")
        try:
            return ClientResult(True, _copy_json(result.value))
        except Fault:
            return ClientResult(False, "CLIENT_PROTOCOL")

    def set_state(self, name, value):
        self.state[name] = _require(value, self.plan["state"][name]["type"])

    def block(self, instructions):
        for node in instructions:
            self.tick()
            op = node["op"]
            evaluate = self.expression
            if op == "set":
                self.set_state(node["name"], evaluate(node["value"]))
            elif op == "call":
                self.results[node["into"]] = self.call(node)
            elif op == "lookup":
                value = evaluate(node["value"])
                try:
                    found = _require(_lookup(value, node["pointer"]), node["type"], "POINTER_TYPE")
                    result = ClientResult(True, found)
                except Fault as error:
                    result = ClientResult(False, str(error))
                self.results[node["into"]] = result
            elif op == "branch_result":
                if node["result"] not in self.results:
                    raise Fault("UNSET_RESULT")
                result = self.results[node["result"]]
                self.set_state(node["bind"], result.value)
                self.block(node["ok"] if result.ok else node["error"])
            elif op == "if":
                test = _require(evaluate(node["condition"]), "boolean")
                self.block(node["then"] if test else node["else"])
            elif op == "repeat_until":
                self.repeat(node)
            elif op == "fail":
                raise Fault(node["code"])
            elif op == "emit":
                if self.call_limit_hit:
                    raise Fault("API_BUDGET")
                self.outcome = Outcome(True, _copy_json(evaluate(node["value"])),
                                       self.steps, self.calls)
            if self.outcome is not None:
                return

    def repeat(self, node):
        for _ in range(node["max_iterations"]):
            self.tick()
            self.block(node["body"])
            if self.outcome is not None or _require(self.expression(node["until"]), "boolean"):
                return
        self.block(node["exhausted"])
        raise Fault("LOOP_BUDGET")


def execute(plan, inputs, *, task_id, contract_id, operations, client,
            step_limit=MAX_STEPS, call_limit=MAX_CALLS):
    """Run one plan. Identity, policy, client, and optional lower limits are trusted."""
    if (type(step_limit) is not int or not 1 <= step_limit <= MAX_STEPS
            or type(call_limit) is not int or not 0 <= call_limit <= MAX_CALLS):
        raise ValueError("invalid host budget")
    operations = _copy_json(operations)
    if type(operations) is not dict or any(
        re.fullmatch(NAME, op) is None or type(signature) is not dict or any(
            re.fullmatch(NAME, arg) is None or type(kind) is not str or kind not in TYPES
            for arg, kind in signature.items()
        ) for op, signature in operations.items()
    ):
        raise ValueError("invalid host capability policy")
    grammar = schema()
    try:
        plan = _copy_json(plan)
        if not _matches(plan, grammar, grammar["$defs"]):
            raise Fault("INVALID_PLAN")
        if plan["task_id"] != task_id or plan["contract_id"] != contract_id:
            raise Fault("IDENTITY_MISMATCH")
        _preflight(plan, operations)
        inputs = _copy_json(inputs)
        if type(inputs) is not dict or inputs.keys() != plan["inputs"].keys():
            raise Fault("INVALID_INPUTS")
        for key, kind in plan["inputs"].items():
            _require(inputs[key], kind, "INVALID_INPUTS")
    except Fault as error:
        return Outcome(False, str(error), 0, 0)
    machine = _Machine(plan, inputs, operations, client, step_limit, call_limit)
    try:
        machine.block(plan["body"])
        if machine.outcome is None:
            raise Fault("NO_RESULT")
        return machine.outcome
    except Fault as error:
        return Outcome(False, str(error), machine.steps, machine.calls)
