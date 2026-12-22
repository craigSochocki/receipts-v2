"""Generation (RRL.md build step 3): dbt models and tests from
validated .rrl.

Only publish factor blocks generate, and only the pipeline
artifacts: one dbt model per factor and one Python test file
per factor, built from the factor's when clauses and inline
examples. The rest of RRL.md's compile surface — published
registration, D1 schema, views, ask samples, and the site
artifacts — is not generated here.

Generation runs the validator first: an invalid rule produces
the validator's errors and no output at all. Output is
deterministic — no timestamps, no unordered iteration.
"""

from pathlib import Path

from . import ast
from .check import validate_source
from .errors import GenError, RrlError
from .parser import parse
from .record import generate_record, generate_record_tests
from .registry import Registry, rules_registry

# Registry model -> (dbt model it reads, alias). The registry's
# "marks" are the rules project's clean_marks; a total of
# campaign_summaries over the mark's window is what the hand-built
# window_totals model computes (its counted and excluded parts
# are that model's definition).
SOURCE_MODELS = {"marks": ("clean_marks", "marks")}
WINDOW_TOTAL_MODEL = ("window_totals", "window_totals")
WINDOW_TOTAL_COLUMN = "total_raised_cents"
DEFAULT_KEYS = ["congress", "candidate_id", "mark_kind"]
TEXT_COLUMNS = ("candidate_id", "mark_kind", "mark")


def _num(raw: str) -> str:
    return raw.replace("_", "")


def _column(registry: Registry, model: str, field: str) -> str:
    # Money fields carry the _cents suffix in the source models.
    if registry.unit_of(model, field) == "cents":
        return f"{field}_cents"
    return field


class SqlGen:
    def __init__(self, registry: Registry):
        self.registry = registry

    def expr(self, expr) -> str:
        if isinstance(expr, ast.Num):
            return _num(expr.raw)
        if isinstance(expr, ast.Str):
            return "'" + expr.value.replace("'", "''") + "'"
        if isinstance(expr, ast.Name):
            if len(expr.parts) == 1:
                return expr.parts[0]
            model, field = expr.parts
            if model not in SOURCE_MODELS:
                raise GenError(f"no source model is mapped for {model}")
            # The inputs CTE selects each source field under its
            # registry name, so calc steps use the bare field.
            return field
        if isinstance(expr, ast.IsCheck):
            name = self.expr(expr.operand)
            if expr.state in ("null", "absent"):
                return f"{name} is {expr.state}"
            return f"{name} = '{expr.state}'"
        if isinstance(expr, ast.Unary):
            if expr.op == "not":
                return f"not ({self.expr(expr.operand)})"
            return f"{expr.op}({self.expr(expr.operand)})"
        if isinstance(expr, ast.BinOp):
            if expr.op == "/":
                # A zero divisor is a stated when case, not an
                # error: the share is null until the case picks it up.
                return f"({self.expr(expr.left)} / nullif({self.expr(expr.right)}, 0))"
            op = {"==": "="}.get(expr.op, expr.op)
            return f"({self.expr(expr.left)} {op} {self.expr(expr.right)})"
        if isinstance(expr, ast.Call):
            if expr.name == "cap":
                value, lo, hi = (self.expr(a) for a in expr.args)
                return f"least(greatest({value}, {lo}), {hi})"
            raise GenError(f"the step-3 generator cannot express {expr.name}() yet")
        raise GenError(f"the step-3 generator cannot express {type(expr).__name__} yet")


def _source_fields(block: ast.Block) -> dict[str, list[str]]:
    """Registry fields the assigns read, by model, in first-use order."""
    used: dict[str, list[str]] = {}

    def walk(expr):
        if isinstance(expr, ast.Name) and len(expr.parts) == 2:
            model, field = expr.parts
            if model in SOURCE_MODELS:
                fields = used.setdefault(model, [])
                if field not in fields:
                    fields.append(field)
        for attr in ("left", "right", "operand"):
            child = getattr(expr, attr, None)
            if child is not None:
                walk(child)
        for arg in getattr(expr, "args", []) or []:
            walk(arg)
        for value in (getattr(expr, "kwargs", {}) or {}).values():
            walk(value)

    for assign in block.assigns:
        if isinstance(assign.expr, ast.Call) and assign.expr.name == "window_total":
            continue
        walk(assign.expr)
    return used


def _window_assign(block: ast.Block) -> ast.Assign | None:
    for assign in block.assigns:
        if isinstance(assign.expr, ast.Call) and assign.expr.name == "window_total":
            return assign
    return None


def _case(branches: list[tuple[str, str]], fallback: str, indent: str) -> str:
    lines = ["case"]
    lines += [f"when {cond} then {value}" for cond, value in branches]
    lines.append(f"else {fallback}")
    lines.append("end")
    return ("\n" + indent).join(lines)


def generate_model(block: ast.Block, source_name: str, registry: Registry) -> str:
    """The dbt model SQL for one publish factor block."""
    sql = SqlGen(registry)
    keys = block.keys or DEFAULT_KEYS
    window = _window_assign(block)
    used = _source_fields(block)
    if not used and window is None:
        raise GenError(f"factor {block.name} reads no sealed inputs")
    primary = "marks" if "marks" in used else next(iter(used))
    dbt_name, alias = SOURCE_MODELS[primary]

    select = [f"{alias}.{key}" for key in keys]
    if block.mark_values:
        select.append(f"{alias}.mark")
    for model, fields in used.items():
        _dbt, model_alias = SOURCE_MODELS[model]
        for field in fields:
            select.append(f"{model_alias}.{_column(registry, model, field)} as {field}")
    if window is not None:
        _dbt, window_alias = WINDOW_TOTAL_MODEL
        select.append(f"{window_alias}.{WINDOW_TOTAL_COLUMN} as {window.name}")

    lines = [
        f"-- Generated by python -m rrl generate from {source_name}. Do not edit by hand.",
        "",
        "with inputs as (",
        "    select",
        ",\n".join("        " + item for item in select),
        f"    from {{{{ ref('{dbt_name}') }}}} as {alias}",
    ]
    if window is not None:
        window_dbt, window_alias = WINDOW_TOTAL_MODEL
        on = " and ".join(f"{window_alias}.{key} = {alias}.{key}" for key in keys)
        lines.append(f"    join {{{{ ref('{window_dbt}') }}}} as {window_alias} on {on}")
    lines += ["),", ""]

    prev = "inputs"
    for assign in block.assigns:
        if assign is window:
            continue
        lines += [
            f"calc_{assign.name} as (",
            f"    select *, {sql.expr(assign.expr)} as {assign.name}",
            f"    from {prev}",
            "),",
            "",
        ]
        prev = f"calc_{assign.name}"

    score_assign = next((a for a in block.assigns if a.unit == "score"), None)
    if score_assign is None:
        raise GenError(f"factor {block.name} declares no score to publish")
    decimals = 1
    for name, precision in block.precisions:
        if name == score_assign.name and "." in precision:
            decimals = len(precision.split(".")[1])

    absent = [w for w in block.whens if w.kind == "absent"]
    outcomes = [w for w in block.whens if w.kind != "absent"]
    score_branches, reason_branches = [], []
    for when in outcomes:
        cond = sql.expr(when.cond)
        if when.kind == "score":
            score_branches.append((cond, sql.expr(when.expr)))
        elif when.kind == "null":
            score_branches.append((cond, "null"))
        else:
            raise GenError(f"the step-3 generator cannot express a '{when.kind}' outcome yet")
        reason_branches.append((cond, f"'{when.reason}'" if when.reason else "null"))
    indent = " " * 8
    items = list(keys)
    items.append(f"round({_case(score_branches, score_assign.name, indent)}, {decimals}) as score")
    items.append(f"{_case(reason_branches, 'null', indent)} as reason")
    lines.append("select")
    lines.append(",\n".join("    " + item for item in items))
    lines.append(f"from {prev}")
    for when in absent:
        lines.append(f"where not ({sql.expr(when.cond)})")
    return "\n".join(lines) + "\n"


def _literal(expr) -> str:
    if isinstance(expr, ast.Num):
        return _num(expr.raw)
    raise GenError("example givens and expectations must be number literals in step 3")


def _expectation(when: ast.When) -> tuple[str, str | None, str | None]:
    """(kind, score literal, reason) for a when or an example's expect."""
    if when.kind == "absent":
        return ("absent", None, None)
    if when.kind == "null":
        return ("null", None, when.reason)
    if when.kind == "score":
        return ("score", _literal(when.expr), when.reason)
    raise GenError(f"the step-3 generator cannot test a '{when.kind}' outcome yet")


def _given_rows(
    givens: list[ast.Assign], tables: dict, registry: Registry, window_name: str | None = None
) -> dict:
    """Fixture rows for one example: {dbt model: {column: value}}."""
    rows: dict[str, dict] = {dbt: {} for dbt in tables}
    for given in givens:
        value = int(_literal(given.expr))
        for model, (dbt_name, _alias) in SOURCE_MODELS.items():
            if registry.unit_of(model, given.name) is not None:
                rows[dbt_name][_column(registry, model, given.name)] = value
                break
        else:
            if window_name is not None and given.name == window_name:
                dbt_name, _alias = WINDOW_TOTAL_MODEL
                rows[dbt_name][WINDOW_TOTAL_COLUMN] = value
            else:
                raise GenError(f"example given {given.name} is not a sealed input")
    return rows


def generate_tests(block: ast.Block, source_name: str, registry: Registry) -> str:
    """The Python test file for one publish factor block.

    Every example becomes a test, and every when clause becomes a
    test: a when already covered by an example (same outcome and
    reason) is the example's test; an uncovered when is
    synthesized from its condition when the condition is a bare
    `x is state` check, and is a generation error otherwise.
    """
    keys = block.keys or DEFAULT_KEYS
    used = _source_fields(block)
    tables: dict[str, list[str]] = {}
    for model, fields in used.items():
        dbt_name, _alias = SOURCE_MODELS[model]
        tables[dbt_name] = list(keys) + ["mark"] + [_column(registry, model, f) for f in fields]
    if _window_assign(block) is not None:
        dbt_name, _alias = WINDOW_TOTAL_MODEL
        tables[dbt_name] = list(keys) + [WINDOW_TOTAL_COLUMN]

    cases: list[tuple[str, dict, tuple]] = []
    covered: set[tuple[str, str | None]] = set()
    window = _window_assign(block)
    window_name = window.name if window is not None else None
    for example in block.examples:
        expect = _expectation(example.expect)
        covered.add((expect[0], expect[2]))
        cases.append(
            (
                f"example_{example.name}",
                _given_rows(example.given, tables, registry, window_name),
                expect,
            )
        )
    for when in block.whens:
        expect = _expectation(when)
        if (expect[0], expect[2]) in covered:
            continue
        covered.add((expect[0], expect[2]))
        cond = when.cond
        if not (isinstance(cond, ast.IsCheck) and isinstance(cond.operand, ast.Name)):
            raise GenError(
                f"when at line {when.line} has no example and its condition "
                "is not a bare `x is state` check to synthesize one from"
            )
        rows: dict[str, dict] = {dbt: {} for dbt in tables}
        column = cond.operand.parts[0]
        for dbt_name, columns in tables.items():
            if column in columns:
                rows[dbt_name][column] = cond.state
        slug = f"{column}_is_{cond.state}"
        cases.append((f"when_{slug}", rows, expect))

    out = [
        f'"""Generated by python -m rrl generate from {source_name}. Do not edit by hand.',
        "",
        f"Tests for the generated {block.name} model: every example and every",
        'when clause in the rule becomes a test below."""',
        "",
        "import re",
        "from pathlib import Path",
        "",
        "import duckdb",
        "",
        f"MODEL = Path(__file__).with_name('{block.name}.sql')",
        f"TABLES = {tables!r}",
        f"TEXT = {TEXT_COLUMNS!r}",
        "",
        "",
        "def run_model(rows_by_table):",
        "    sql = MODEL.read_text()",
        "    sql = re.sub(r\"\\{\\{\\s*ref\\('([a-z_]+)'\\)\\s*\\}\\}\", r'\"\\1\"', sql)",
        "    con = duckdb.connect()",
        "    for table, columns in TABLES.items():",
        "        types = ', '.join(",
        "            c + ' ' + ('varchar' if c in TEXT else 'bigint') for c in columns",
        "        )",
        "        con.execute(f'create table \"{table}\" ({types})')",
        "        row = rows_by_table.get(table, {})",
        "        present = [c for c in columns if c in row]",
        "        marks = ', '.join('?' for _ in present)",
        "        con.execute(",
        "            f'insert into \"{table}\" ({', '.join(present)}) values ({marks})',",
        "            [row[c] for c in present],",
        "        )",
        "    return con.execute(f'select * from ({sql})').fetchall()",
        "",
    ]
    base: dict[str, object] = {
        key: 119 if key == "congress" else "current" if key == "mark_kind" else "TEST"
        for key in keys
    }
    base["mark"] = "clean"
    for name, rows, expect in cases:
        merged: dict[str, dict] = {}
        for dbt_name, columns in tables.items():
            row: dict[str, object] = {c: 0 for c in columns if c not in TEXT_COLUMNS}
            row.update(base)
            row.update(rows.get(dbt_name, {}))
            merged[dbt_name] = {c: row[c] for c in columns}
        out.append("")
        out.append("")
        out.append(f"def test_{name}():")
        out.append(f"    rows = run_model({merged!r})")
        kind, score, reason = expect
        if kind == "absent":
            out.append("    assert rows == []")
        else:
            out.append("    assert len(rows) == 1")
            if kind == "null":
                out.append("    assert rows[0][3] is None")
            else:
                out.append(f"    assert float(rows[0][3]) == {score}")
            out.append(f"    assert rows[0][4] == {reason!r}")
    return "\n".join(out) + "\n"


def generate_source(
    source: str, source_name: str, registry: Registry | None = None
) -> tuple[list, list, dict[str, str]]:
    """(errors, warnings, outputs) for one .rrl source text.

    Outputs maps file name to content: <factor>.sql and
    test_<factor>_generated.py per publish factor. On any
    validation error the outputs are empty — no partial output.
    """
    registry = registry or rules_registry()
    errors, warnings = validate_source(source, source_name, registry)
    if errors:
        return errors, warnings, {}
    parsed = parse(source, source_name)
    outputs: dict[str, str] = {}
    try:
        for block in parsed.blocks:
            if block.kind == "record":
                outputs[f"{block.name}.sql"] = generate_record(
                    block, parsed.maps, source_name, registry
                )
                outputs[f"test_{block.name}_generated.py"] = generate_record_tests(
                    block, source_name
                )
                continue
            if block.kind != "publish" or block.status == "not_scored":
                continue
            outputs[f"{block.name}.sql"] = generate_model(block, source_name, registry)
            outputs[f"test_{block.name}_generated.py"] = generate_tests(block, source_name, registry)
    except GenError as err:
        error = RrlError(
            source_name, 1, str(err), "extend the generator, or simplify the rule."
        )
        return [error], warnings, {}
    return [], warnings, outputs


def generate_file(
    path: str | Path, registry: Registry | None = None
) -> tuple[list, list, dict[str, str]]:
    path = Path(path)
    return generate_source(path.read_text(), path.name, registry)
