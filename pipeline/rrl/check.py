"""The validator: strict units, sealed inputs, and the compile
rules from RRL.md (explain, why, three states, retention, roster,
the pilot escape hatch). No generation happens here.
"""

from pathlib import Path

from . import ast
from .errors import RrlError
from .parser import parse
from .registry import Registry, rules_registry

UNITS = ("cents", "share", "score", "count", "weight", "kind", "side", "answer")
FACTOR_NAMES = ("funding", "votes", "promises", "conduct")
FUNCTIONS = (
    "cap",
    "weighted",
    "renormalize",
    "dial",
    "sum",
    "count",
    "weighted_mean",
    "window_total",
)


class Checker:
    def __init__(self, source: str, path: str, registry: Registry):
        self.source = source
        self.lines = source.splitlines()
        self.path = path
        self.registry = registry
        self.errors: list[RrlError] = []
        self.warnings: list[str] = []
        self.maps: dict[str, ast.MapBlock] = {}

    def fail(self, node, message: str, fix: str, span_node=None):
        at = span_node or node
        text = self.lines[at.line - 1] if at.line <= len(self.lines) else ""
        span = max(at.end - at.offset, 1) if at.offset else 1
        self.errors.append(RrlError(self.path, at.line, message, fix, text, at.col, span))

    # -- units ----------------------------------------------------------
    def unit_of(self, expr, env: dict) -> str | None:
        if isinstance(expr, ast.Num):
            return "num"
        if isinstance(expr, ast.Str):
            return "text"
        if isinstance(expr, ast.RangeLit):
            return "range"
        if isinstance(expr, ast.ListLit):
            return "list"
        if isinstance(expr, ast.Pair):
            return self.unit_of(expr.value, env)
        if isinstance(expr, ast.Name):
            return self.unit_of_name(expr, env)
        if isinstance(expr, ast.IsCheck):
            self.unit_of(expr.operand, env)
            return "bool"
        if isinstance(expr, ast.Unary):
            unit = self.unit_of(expr.operand, env)
            return "bool" if expr.op == "not" else unit
        if isinstance(expr, ast.Call):
            return self.unit_of_call(expr, env)
        if isinstance(expr, ast.BinOp):
            return self.unit_of_binop(expr, env)
        return None

    def unit_of_name(self, expr: ast.Name, env: dict) -> str | None:
        if len(expr.parts) == 1:
            return env.get(expr.parts[0], "num")
        model, field = expr.parts[0], expr.parts[1]
        if field == "score" and model in FACTOR_NAMES:
            return "score"
        unit = self.registry.unit_of(model, field)
        if unit is None:
            self.fail(
                expr,
                f"unknown field {model}.{field}",
                "publish blocks may only read fields in the registry built "
                "from the dbt manifest; check the name, or add the field "
                "upstream first.",
            )
        return unit

    def unit_of_call(self, expr: ast.Call, env: dict) -> str | None:
        if expr.name in self.maps:
            return self.unit_of_lookup(expr, env)
        if expr.name not in FUNCTIONS:
            self.fail(
                expr,
                f"function {expr.name} is not in the language",
                "the closed list is cap, weighted, renormalize, dial, sum, "
                "count, weighted_mean; a window total is an assignment "
                "written as a total block (total of <model> / over the "
                "mark's window / counting ... / excluding ...).",
            )
            return None
        if expr.name == "cap":
            return self.unit_of(expr.args[0], env) if expr.args else None
        if expr.name == "dial":
            return "weight"
        if expr.name == "count":
            return "count"
        if expr.name == "sum":
            return self.unit_of(expr.args[0], env) if expr.args else None
        if expr.name == "weighted_mean":
            return "score"
        if expr.name == "renormalize":
            return "score"
        if expr.name == "weighted":
            for arg in expr.args:
                unit = self.unit_of(arg, env)
                if unit not in ("score", "num", None):
                    self.fail(
                        arg,
                        f"weighted blends scores, not {unit}",
                        "blend only factor scores; convert anything else first.",
                    )
            return "score"
        if expr.name == "window_total":
            return self.unit_of_window_total(expr, env)
        return None

    def unit_of_lookup(self, expr: ast.Call, env: dict) -> str | None:
        unit = self.unit_of(expr.args[0], env) if len(expr.args) == 1 else None
        if unit != "kind":
            self.fail(
                expr,
                f"map {expr.name} looks up one kind",
                f"write {expr.name}(<model>.<field>) with a field that names a kind.",
            )
            return None
        return self.maps[expr.name].unit

    def unit_of_window_total(self, expr: ast.Call, env: dict) -> str | None:
        if not expr.args or not isinstance(expr.args[0], ast.Name):
            self.fail(
                expr,
                "a total takes a source model first",
                "write total of campaign_summaries, over the mark's window, "
                "counting individual, committee, party, "
                "excluding own_money, loans, transfers.",
            )
            return None
        model = expr.args[0].parts[0]
        if not self.registry.has_model(model):
            self.fail(
                expr.args[0],
                f"unknown source {model}",
                "a total may only read a model in the registry built from the dbt manifest.",
            )
            return None
        for key, wording in (("parts", "counting"), ("exclude", "excluding")):
            listed = expr.kwargs.get(key)
            if listed is None:
                continue
            for item in listed.items:
                field = item.parts[0] if isinstance(item, ast.Name) else None
                if field is None or self.registry.unit_of(model, field) is None:
                    self.fail(
                        item,
                        f"unknown field {model}.{field}",
                        f"{wording} names fields of {model} that are in the registry.",
                    )
        return "cents"

    def unit_of_binop(self, expr: ast.BinOp, env: dict) -> str | None:
        left = self.unit_of(expr.left, env)
        right = self.unit_of(expr.right, env)
        if left is None or right is None:
            return None
        op = expr.op
        if op in ("and", "or"):
            return "bool"
        if op in ("==", "<=", ">=", "<", ">"):
            if left != right and "num" not in (left, right):
                self.fail(
                    expr,
                    f"can't compare {left} to {right}",
                    "comparisons need matching units.",
                    expr.right,
                )
            return "bool"
        if op in ("+", "-"):
            if left == right:
                return left
            if left == "num" and right in ("share", "score", "weight"):
                return right
            if right == "num" and left in ("share", "score", "weight"):
                return left
            verb = "add" if op == "+" else "subtract"
            fix = (
                "convert money to a share first (cents / cents), or drop it from the score."
                if "cents" in (left, right)
                else "operands of + and - must share a unit."
            )
            self.fail(
                expr,
                f"can't {verb} {left} to {right}"
                if op == "+"
                else f"can't {verb} {right} from {left}",
                fix,
                expr.right,
            )
            return None
        if op == "*":
            if left == "num" and right == "num":
                return "num"
            if left == "num":
                return "score" if right == "share" else right
            if right == "num":
                return "score" if left == "share" else left
            self.fail(
                expr,
                f"can't multiply {left} by {right}",
                "multiplication is a plain number times a unit, nothing else.",
                expr.right,
            )
            return None
        if op == "/":
            if left == right and left in ("cents", "count"):
                return "share"
            if right == "num":
                return left
            self.fail(
                expr,
                f"can't divide {left} by {right}",
                "a share comes only from cents / cents (or count / count).",
                expr.right,
            )
            return None
        return None

    # -- blocks -----------------------------------------------------------
    def check_file(self, parsed: ast.FileAst):
        if parsed.version is None:
            self.errors.append(
                RrlError(
                    self.path,
                    1,
                    "the file has no version",
                    "start the file with version <n> and applies_to congress >= <n>.",
                )
            )
        if parsed.applies_to is None:
            self.errors.append(
                RrlError(
                    self.path,
                    1,
                    "the file has no applies_to",
                    "add applies_to congress >= <n>; rules are frozen by congress.",
                )
            )
        self.maps = {map_block.name: map_block for map_block in parsed.maps}
        for block in parsed.blocks:
            self.check_block(block)
        for map_block in parsed.maps:
            self.check_map(map_block)
        for cap in parsed.caps:
            self.check_cap(cap)

    def check_block(self, block: ast.Block):
        env: dict[str, str] = {}
        for assign in block.assigns:
            unit = self.unit_of(assign.expr, env)
            if assign.unit is not None:
                self.check_assign(block, assign, unit)
                env[assign.name] = assign.unit
            elif unit is not None:
                env[assign.name] = unit
        for when in block.whens:
            if when.cond is not None:
                self.unit_of(when.cond, env)
            if when.expr is not None:
                self.unit_of(when.expr, env)
        for map_block in block.maps:
            self.check_map(map_block)
        for cap in block.caps:
            self.check_cap(cap)
        for raw in block.raw_sql:
            if raw.reason is None:
                self.fail(
                    raw,
                    "raw_sql has no reason",
                    'the escape hatch takes a mandatory reason: raw_sql "..." reason: "...".',
                )
            else:
                self.warnings.append(f"escape hatch in {block.name}: {raw.reason}")
        if block.explain is None:
            self.fail(
                block,
                f"{block.kind} {block.name} has no explain",
                'add an explain """ ... """ block; no explain, no compile.',
            )
        else:
            for name in block.explain_placeholders:
                if name not in env and name not in FACTOR_NAMES:
                    self.fail(
                        block,
                        f"explain names {{{name}}}, which {block.name} never computes",
                        "placeholders must name a value this block computes.",
                    )
        for decl in block.inputs:
            self.check_input(decl)
        for stamp in block.stamps:
            if stamp.why is None:
                self.fail(
                    stamp,
                    f"stamp {stamp.label!r} has no why",
                    'add why: "..." — every judgment constant carries its reason.',
                )
        if block.kind == "evaluate":
            self.check_three_states(block)
        if block.kind == "record":
            self.check_record(block)

    def check_record(self, block: ast.Block):
        for when in block.whens:
            if when.kind != "absent":
                self.fail(
                    when,
                    f"record {block.name} has a {when.kind} outcome",
                    "a record holds facts, so its when clauses only leave a row out: => absent.",
                )
        if not block.keys or not any(a.unit == "weight" for a in block.assigns):
            self.fail(
                block,
                f"record {block.name} needs keys and a weight",
                "write keyed by <field>, ... and weight : weight = <map>(<model>.<field>).",
            )

    def check_assign(self, block: ast.Block, assign: ast.Assign, unit: str | None):
        if unit is None or unit == assign.unit or unit == "num":
            return
        if assign.unit == "score" and unit == "share":
            self.fail(
                assign,
                "a share is not a score until it is converted",
                "write the conversion: score = 100 * (1 - share).",
                assign.expr,
            )
        elif assign.unit == "cents" and unit == "share":
            self.fail(
                assign,
                "a share can never be published as money",
                "money is integer cents from the filings; a share is a ratio.",
                assign.expr,
            )
        else:
            self.fail(
                assign,
                f"can't assign {unit} to {assign.name} : {assign.unit}",
                f"{assign.name} is declared {assign.unit}; the expression is {unit}.",
                assign.expr,
            )

    def check_map(self, map_block: ast.MapBlock):
        keys = [e.key for e in map_block.entries]
        if "_" not in keys:
            self.fail(
                map_block,
                f"map {map_block.name} has no _ default",
                "add a _ entry; an unclassified input must never fall through silently.",
            )
        for entry in map_block.entries:
            if entry.why is None:
                self.fail(
                    entry,
                    f"map entry {entry.key} has no why",
                    'add why: "..." — every judgment constant carries its reason.',
                )

    def check_cap(self, cap: ast.CapStmt):
        if cap.why is None:
            self.fail(
                cap,
                f"{cap.kind} has no why",
                'add why: "..." — every judgment constant carries its reason.',
            )

    def check_input(self, decl: ast.InputDecl):
        if decl.retention is None:
            self.fail(
                decl,
                f"input {decl.name} declares no retention",
                "add retention = local_only; every visitor input states its retention.",
            )
        elif decl.retention != "local_only":
            self.fail(
                decl,
                f"input {decl.name} declares retention = {decl.retention}",
                "in v1 the only legal retention is local_only; the profile "
                "never leaves the browser.",
            )
        if isinstance(decl.stops, ast.ListLit):
            keys = []
            for item in decl.stops.items:
                if isinstance(item, ast.Pair):
                    keys.append(item.key)
                    if item.why is None:
                        self.fail(
                            item,
                            f"dial stop {item.key} has no why",
                            'add why: "..." — every judgment constant carries its reason.',
                        )
            if decl.default is not None and keys and decl.default not in keys:
                self.fail(
                    decl,
                    f"input {decl.name} defaults to {decl.default}, which is not one of its stops",
                    "the default must be one of the declared stops.",
                )

    def check_three_states(self, block: ast.Block):
        consumed = set()
        for assign in block.assigns:
            stack = [assign.expr]
            while stack:
                expr = stack.pop()
                if (
                    isinstance(expr, ast.Name)
                    and len(expr.parts) == 1
                    and expr.parts[0] in FACTOR_NAMES
                ):
                    consumed.add(expr.parts[0])
                for attr in ("left", "right", "operand"):
                    child = getattr(expr, attr, None)
                    if child is not None:
                        stack.append(child)
                stack.extend(getattr(expr, "args", []) or [])
                stack.extend((getattr(expr, "kwargs", {}) or {}).values())
        handled: dict[str, set] = {"null": set(), "absent": set()}
        for when in block.whens:
            cond = when.cond
            if (
                isinstance(cond, ast.IsCheck)
                and isinstance(cond.operand, ast.Name)
                and cond.state in handled
            ):
                handled[cond.state].add(cond.operand.parts[0])
        for factor in sorted(consumed):
            for state in ("null", "absent"):
                if factor not in handled[state]:
                    self.fail(
                        block,
                        f"the verdict uses {factor} but never says "
                        f"what happens when {factor} is {state}",
                        f"add when {factor} is {state} => renormalize; every "
                        "consumer handles value, null and absent.",
                    )


def validate_source(source: str, path: str, registry: Registry | None = None) -> tuple[list, list]:
    """Returns (errors, warnings) for one .rrl source text."""
    registry = registry or rules_registry()
    try:
        parsed = parse(source, path)
    except RrlError as err:
        return [err], []
    checker = Checker(source, path, registry)
    checker.check_file(parsed)
    return checker.errors, checker.warnings


def validate_file(path: str | Path, registry: Registry | None = None) -> tuple[list, list]:
    path = Path(path)
    return validate_source(path.read_text(), path.name, registry)


def validate_ruleset(directory: str | Path, registry: Registry | None = None) -> tuple[list, list]:
    """Validate every .rrl in a directory, plus roster completeness."""
    directory = Path(directory)
    errors: list = []
    warnings: list = []
    roster: list | None = None
    factors: set[str] = set()
    for file in sorted(directory.glob("*.rrl")):
        errs, warns = validate_file(file, registry)
        errors.extend(errs)
        warnings.extend(warns)
        if file.stem != "verdict":
            factors.add(file.stem)
        if errs:
            continue
        parsed = parse(file.read_text(), file.name)
        for block in parsed.blocks:
            if block.roster is not None:
                roster = block.roster
    if roster is not None:
        for name in roster:
            if name not in factors:
                errors.append(
                    RrlError(
                        "verdict.rrl",
                        1,
                        f"roster names {name}, but no factor file defines it",
                        "write the factor file, or remove it from the roster deliberately.",
                    )
                )
        for name in sorted(factors):
            if name not in roster:
                errors.append(
                    RrlError(
                        "verdict.rrl",
                        1,
                        f"factor {name} is not on the roster",
                        "add it to the roster in verdict.rrl, or delete the file; "
                        "a factor never joins or leaves the verdict silently.",
                    )
                )
    return errors, warnings
