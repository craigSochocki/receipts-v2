"""AST nodes. Every node carries the position of its first token."""

from dataclasses import dataclass, field


@dataclass
class Node:
    line: int = 0
    col: int = 0
    offset: int = 0
    end: int = 0


@dataclass
class Num(Node):
    raw: str = ""


@dataclass
class Str(Node):
    value: str = ""


@dataclass
class Name(Node):
    parts: tuple = ()


@dataclass
class ListLit(Node):
    items: list = field(default_factory=list)


@dataclass
class Pair(Node):
    key: str = ""
    value: object = None
    why: str | None = None


@dataclass
class RangeLit(Node):
    lo: str = ""
    hi: str = ""


@dataclass
class Call(Node):
    name: str = ""
    args: list = field(default_factory=list)
    kwargs: dict = field(default_factory=dict)


@dataclass
class BinOp(Node):
    op: str = ""
    left: object = None
    right: object = None


@dataclass
class Unary(Node):
    op: str = ""
    operand: object = None


@dataclass
class IsCheck(Node):
    operand: object = None
    state: str = ""  # null | absent | a bare name like no_money


@dataclass
class Assign(Node):
    name: str = ""
    unit: str | None = None
    expr: object = None


@dataclass
class When(Node):
    cond: object = None
    kind: str = ""  # absent | null | score | weight | renormalize | bare
    expr: object = None
    reason: str | None = None


@dataclass
class Example(Node):
    name: str = ""
    given: list = field(default_factory=list)
    expect: When | None = None


@dataclass
class MapEntry(Node):
    key: str = ""
    value: object = None
    why: str | None = None


@dataclass
class MapBlock(Node):
    name: str = ""
    unit: str = ""
    entries: list = field(default_factory=list)


@dataclass
class CapStmt(Node):
    kind: str = ""  # cap | limit
    left: object = None
    bound: object = None
    of: str | None = None
    why: str | None = None


@dataclass
class InputDecl(Node):
    name: str = ""
    type_name: str = ""  # map | dial
    stops: object = None
    default: str | None = None
    retention: str | None = None
    retention_line: int = 0


@dataclass
class Stamp(Node):
    cond: object = None
    label: str = ""
    why: str | None = None


@dataclass
class RawSql(Node):
    sql: str = ""
    reason: str | None = None


@dataclass
class Block(Node):
    kind: str = ""  # publish | record | factor | evaluate | file
    name: str = ""
    keys: list = field(default_factory=list)
    mark_values: list = field(default_factory=list)
    assigns: list = field(default_factory=list)
    whens: list = field(default_factory=list)
    examples: list = field(default_factory=list)
    maps: list = field(default_factory=list)
    caps: list = field(default_factory=list)
    inputs: list = field(default_factory=list)
    stamps: list = field(default_factory=list)
    roster: list | None = None
    explain: str | None = None
    explain_placeholders: list = field(default_factory=list)
    status: str | None = None
    raw_sql: list = field(default_factory=list)
    precisions: list = field(default_factory=list)


@dataclass
class FileAst(Node):
    version: int | None = None
    applies_to: int | None = None
    blocks: list = field(default_factory=list)
    maps: list = field(default_factory=list)
    caps: list = field(default_factory=list)
