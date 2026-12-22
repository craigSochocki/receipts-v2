"""Recursive-descent parser for the .rrl grammar in RRL.md.

The vocabulary is closed: anything outside the grammar sketch is a
syntax error with a fix hint, not a silent extension.
"""

import re
from typing import NoReturn

from . import ast
from .errors import RrlError
from .lexer import Token, tokenize

COMPARE = ("==", "<=", ">=", "<", ">")


class Parser:
    def __init__(self, source: str, path: str):
        self.source = source
        self.path = path
        self.lines = source.splitlines()
        self.tokens = tokenize(source, path)
        self.pos = 0

    # -- token plumbing -------------------------------------------------
    def peek(self, ahead: int = 0) -> Token:
        return self.tokens[min(self.pos + ahead, len(self.tokens) - 1)]

    def next(self) -> Token:
        tok = self.tokens[self.pos]
        self.pos = min(self.pos + 1, len(self.tokens) - 1)
        return tok

    def at(self, text: str) -> bool:
        return self.peek().text == text

    def eat(self, text: str) -> Token | None:
        if self.at(text):
            return self.next()
        return None

    def expect(self, text: str, fix: str) -> Token:
        if not self.at(text):
            self.fail(f"expected {text!r}, found {self.peek().text!r}", self.peek(), fix)
        return self.next()

    def fail(self, message: str, tok: Token, fix: str, span: int = 1) -> NoReturn:
        text = self.lines[tok.line - 1] if tok.line <= len(self.lines) else ""
        raise RrlError(self.path, tok.line, message, fix, text, tok.col, span)

    def node(self, cls, first: Token, **kw):
        end = self.tokens[self.pos - 1] if self.pos else first
        return cls(line=first.line, col=first.col, offset=first.offset, end=end.end, **kw)

    # -- file -----------------------------------------------------------
    def parse_file(self) -> ast.FileAst:
        first = self.peek()
        out = ast.FileAst(line=first.line, col=first.col, offset=first.offset)
        if self.at("version"):
            self.next()
            out.version = int(self.next().text)
        if self.at("applies_to"):
            self.next()
            self.expect("congress", "applies_to names a congress, e.g. applies_to congress >= 119.")
            self.expect(">=", "applies_to takes >=, e.g. applies_to congress >= 119.")
            out.applies_to = int(self.next().text)
        while self.peek().kind != "EOF":
            if self.at("publish") or self.at("factor") or self.at("evaluate"):
                out.blocks.append(self.parse_block())
            elif self.at("map"):
                out.maps.append(self.parse_map())
            elif self.at("cap") or self.at("limit"):
                out.caps.append(self.parse_cap())
            else:
                tok = self.peek()
                self.fail(
                    f"{tok.text!r} does not start a block",
                    tok,
                    "a file holds publish factor, factor, evaluate, map, cap or limit blocks.",
                )
        return out

    def parse_block(self) -> ast.Block:
        first = self.next()
        kind = first.text
        if kind == "publish":
            if self.eat("record"):
                kind = "record"
            else:
                self.expect("factor", "write publish factor <name> or publish record <name>.")
        name = self.next()
        if name.kind != "IDENT":
            self.fail("a block needs a name", name, "write e.g. publish factor funding { ... }.")
        block = ast.Block(
            kind=kind, name=name.text, line=first.line, col=first.col, offset=first.offset
        )
        self.expect("{", "open the block with {.")
        while not self.at("}"):
            if self.peek().kind == "EOF":
                self.fail("block is never closed", first, "close the block with }.")
            self.parse_stmt(block)
        self.next()
        return block

    # -- statements -----------------------------------------------------
    def parse_stmt(self, block: ast.Block):
        tok = self.peek()
        word = tok.text
        if word == "for":
            self.parse_for(block)
        elif word == "keyed":
            self.next()
            self.expect("by", "write keyed by <field>, <field>.")
            block.keys = self.parse_ident_list()
        elif word == "when":
            block.whens.append(self.parse_when())
        elif word == "explain":
            self.next()
            text = self.next()
            if text.kind != "TEXT":
                self.fail(
                    'explain takes a """ block',
                    text,
                    'write explain """ ... """ with the text inside.',
                )
            block.explain = text.text[3:-3]
            block.explain_placeholders = re.findall(r"\{(\w+)\}", block.explain)
        elif word == "example":
            block.examples.append(self.parse_example())
        elif word == "map":
            block.maps.append(self.parse_map())
        elif word in ("cap", "limit"):
            block.caps.append(self.parse_cap())
        elif word == "input":
            block.inputs.append(self.parse_input())
        elif word == "roster":
            self.next()
            self.expect("=", "write roster = [funding, votes, ...].")
            roster = self.parse_expr()
            block.roster = [i.parts[0] for i in roster.items if isinstance(i, ast.Name)]
        elif word == "status":
            self.next()
            self.expect("=", "write status = not_scored.")
            block.status = self.next().text
        elif word == "precision":
            self.next()
            name = self.next().text
            self.expect("=", "write precision score = 0.1.")
            block.precisions.append((name, self.next().text))
        elif word == "raw_sql":
            block.raw_sql.append(self.parse_raw_sql())
        elif word == "stamp":
            block.stamps.append(self.parse_stamp())
        elif tok.kind == "IDENT" and self.peek(1).text in (":", "="):
            block.assigns.append(self.parse_assign())
        else:
            self.fail(
                f"{word!r} does not start a statement",
                tok,
                "statements are assignments, when, explain, example, map, cap, "
                "limit, input, roster, status, precision, raw_sql or stamp.",
            )

    def parse_for(self, block: ast.Block):
        self.next()  # for
        self.expect("each", "write for each member, mark in [current, career].")
        self.parse_ident_list()
        self.expect("in", "write for each member, mark in [current, career].")
        values = self.parse_expr()
        if isinstance(values, ast.ListLit):
            block.mark_values = [i.parts[0] for i in values.items if isinstance(i, ast.Name)]

    def parse_ident_list(self):
        names = [self.next().text]
        while self.eat(","):
            names.append(self.next().text)
        return names

    def parse_assign(self) -> ast.Assign:
        first = self.next()
        unit = None
        if self.eat(":"):
            unit = self.next().text
        self.expect("=", "an assignment takes =.")
        expr = self.parse_total() if self.at("total") else self.parse_expr()
        return self.node(ast.Assign, first, name=first.text, unit=unit, expr=expr)

    def parse_total(self) -> ast.Call:
        """A window total, written as a block (Dec 22, 2026):

            money_raised : cents = total of campaign_summaries
              over the mark's window
              counting individual, committee, party
              excluding own_money, loans, transfers

        Builds the same Call node the window_total(...) call used
        to, so the checker and the generators see no difference.
        """
        first = self.expect("total", "a total starts with total.")
        self.expect("of", "write total of <model>, e.g. total of campaign_summaries.")
        source = self.next()
        if source.kind != "IDENT":
            self.fail(
                "a total names its source model",
                source,
                "write total of campaign_summaries.",
            )
        self.expect("over", "a total states its window: over the mark's window.")
        self.eat("the")
        mark = self.next()
        if mark.text not in ("mark", "mark's"):
            self.fail("a total runs over the mark's window", mark, "write over the mark's window.")
        window = self.expect("window", "write over the mark's window.")
        self.expect("counting", "a total states what it counts: counting <field>, <field>.")
        parts = self.parse_name_list()
        self.expect("excluding", "a total states what it leaves out: excluding <field>, <field>.")
        exclude = self.parse_name_list()
        over = ast.Name(
            line=mark.line,
            col=mark.col,
            offset=mark.offset,
            end=window.end,
            parts=("mark", "window"),
        )
        return self.node(
            ast.Call,
            first,
            name="window_total",
            args=[self.node(ast.Name, source, parts=(source.text,))],
            kwargs={"over": over, "parts": parts, "exclude": exclude},
        )

    def parse_name_list(self) -> ast.ListLit:
        first = self.peek()
        items = []
        tok = self.next()
        items.append(self.node(ast.Name, tok, parts=(tok.text,)))
        while self.eat(","):
            tok = self.next()
            items.append(self.node(ast.Name, tok, parts=(tok.text,)))
        return self.node(ast.ListLit, first, items=items)

    def parse_when(self) -> ast.When:
        first = self.expect("when", "a when clause starts with when.")
        cond = self.parse_expr()
        self.expect("=>", "a when clause takes => before its outcome.")
        return self.parse_outcome(first, cond)

    def parse_outcome(self, first: Token, cond) -> ast.When:
        tok = self.peek()
        if tok.text == "absent":
            self.next()
            return self.node(ast.When, first, cond=cond, kind="absent")
        if tok.text == "null":
            self.next()
            reason = self.parse_reason()
            return self.node(ast.When, first, cond=cond, kind="null", reason=reason)
        if tok.text == "score":
            self.next()
            self.eat("=")  # examples write expect score = 0
            expr = self.parse_expr()
            reason = self.parse_reason()
            return self.node(ast.When, first, cond=cond, kind="score", expr=expr, reason=reason)
        if tok.text == "weight" and cond is None:  # a record's example: expect weight = 0.5
            self.next()
            self.expect("=", "write expect weight = 0.5.")
            return self.node(ast.When, first, kind="weight", expr=self.parse_expr())
        if tok.text == "renormalize":
            self.next()
            return self.node(ast.When, first, cond=cond, kind="renormalize")
        self.fail(
            f"when outcome {tok.text!r} is not in the language",
            tok,
            "outcomes are absent, null with a reason, score <n> with a reason, or renormalize.",
        )

    def parse_reason(self) -> str:
        self.expect(",", "an outcome takes , reason <code>.")
        self.expect("reason", "state the reason: , reason no_countable_money.")
        return self.next().text

    def parse_example(self) -> ast.Example:
        first = self.expect("example", "an example starts with example.")
        name = self.next().text
        self.expect("{", "open the example with {.")
        self.expect("given", "an example states its inputs with given.")
        given = []
        while True:
            gname = self.next()
            self.expect("=", "given takes name = value pairs.")
            given.append(self.node(ast.Assign, gname, name=gname.text, expr=self.parse_expr()))
            if not self.eat(","):
                break
            if self.at("expect"):
                break
        self.expect("expect", "an example states its outcome with expect.")
        expect = self.parse_outcome(first, None)
        self.expect("}", "close the example with }.")
        return self.node(ast.Example, first, name=name, given=given, expect=expect)

    def parse_map(self) -> ast.MapBlock:
        first = self.expect("map", "a map starts with map.")
        name = self.next().text
        self.expect(":", "write map <name> : <unit> { ... }.")
        unit = self.next().text
        self.expect("{", "open the map with {.")
        entries = []
        while not self.at("}"):
            key = self.next()
            if key.kind == "EOF":
                self.fail("map is never closed", first, "close the map with }.")
            self.expect("=>", "a map entry takes =>, e.g. passage => 1.0.")
            value = self.parse_expr()
            why = self.parse_why()
            entries.append(self.node(ast.MapEntry, key, key=key.text, value=value, why=why))
        self.next()
        return self.node(ast.MapBlock, first, name=name, unit=unit, entries=entries)

    def parse_why(self) -> str | None:
        if not self.at("why"):
            return None
        self.next()
        self.expect(":", 'a why takes why: "...".')
        tok = self.next()
        if tok.kind not in ("STRING", "TEXT"):
            self.fail("why takes a quoted string", tok, 'write why: "..." with the reason quoted.')
        return tok.text.strip('"')

    def parse_cap(self) -> ast.CapStmt:
        first = self.next()
        left = self.parse_add()
        self.expect("<=", "a cap takes <=, e.g. cap procedural_share <= 0.25 of votes.")
        bound = self.parse_add()
        of = None
        if self.eat("of"):
            of = self.next().text
        if self.at("level"):
            self.next()
        why = self.parse_why()
        return self.node(
            ast.CapStmt, first, kind=first.text, left=left, bound=bound, of=of, why=why
        )

    def parse_raw_sql(self) -> ast.RawSql:
        first = self.expect("raw_sql", "the escape hatch starts with raw_sql.")
        sql = self.next()
        if sql.kind != "STRING":
            self.fail(
                "raw_sql takes a quoted SQL string", sql, 'write raw_sql "..." reason: "...".'
            )
        reason = None
        if self.eat("reason"):
            self.expect(":", 'the hatch takes reason: "...".')
            tok = self.next()
            reason = tok.text.strip('"') if tok.kind in ("STRING", "TEXT") else None
        return self.node(ast.RawSql, first, sql=sql.text, reason=reason)

    def parse_input(self) -> ast.InputDecl:
        first = self.expect("input", "a visitor input starts with input.")
        name = self.next().text
        self.expect(":", "write input <name> : <type>.")
        type_tok = self.next()
        decl = self.node(ast.InputDecl, first, name=name, type_name=type_tok.text)
        if type_tok.text == "map":
            self.next()  # source type
            self.expect("->", "a map input takes map <from> -> <to>.")
            self.next()  # target type
        if type_tok.text == "dial" and self.at("per"):
            self.next()
            self.next()  # cluster
        if self.eat("{"):
            while not self.at("}"):
                self.parse_input_field(decl)
            self.next()
        elif self.at("retention"):
            self.parse_input_field(decl)
        return decl

    def parse_input_field(self, decl: ast.InputDecl):
        tok = self.next()
        self.expect("=", f"input {tok.text} takes =.")
        if tok.text == "stops":
            decl.stops = self.parse_expr()
        elif tok.text == "default":
            decl.default = self.next().text
        elif tok.text == "retention":
            decl.retention = self.next().text
            decl.retention_line = tok.line
        else:
            self.fail(
                f"input field {tok.text!r} is not in the language",
                tok,
                "input fields are stops, default and retention.",
            )

    def parse_stamp(self) -> ast.Stamp:
        first = self.expect("stamp", "a stamp starts with stamp.")
        cond = self.parse_expr()
        self.expect("=>", "a stamp takes => before its label.")
        label = self.next()
        if label.kind != "STRING":
            self.fail(
                "a stamp label is a quoted string", label, 'write stamp blend > 85 => "EARNED IT".'
            )
        why = self.parse_why()
        return self.node(ast.Stamp, first, cond=cond, label=label.text.strip('"'), why=why)

    # -- expressions ----------------------------------------------------
    def parse_expr(self):
        return self.parse_or()

    def parse_or(self):
        left = self.parse_and()
        while self.at("or"):
            op = self.next()
            left = self._bin(op, left, self.parse_and())
        return left

    def parse_and(self):
        left = self.parse_compare()
        while self.at("and"):
            op = self.next()
            left = self._bin(op, left, self.parse_compare())
        return left

    def parse_compare(self):
        left = self.parse_add()
        while self.peek().text in COMPARE:
            op = self.next()
            right = self.parse_add()
            left = self._bin(op, left, right)
        return left

    def parse_add(self):
        left = self.parse_mul()
        while self.peek().text in ("+", "-"):
            op = self.next()
            left = self._bin(op, left, self.parse_mul())
        return left

    def parse_mul(self):
        left = self.parse_unary()
        while self.peek().text in ("*", "/"):
            op = self.next()
            left = self._bin(op, left, self.parse_unary())
        return left

    def _bin(self, op: Token, left, right):
        return ast.BinOp(
            line=left.line,
            col=left.col,
            offset=left.offset,
            end=right.end,
            op=op.text,
            left=left,
            right=right,
        )

    def parse_unary(self):
        tok = self.peek()
        if tok.text in ("not", "-"):
            self.next()
            operand = self.parse_unary()
            return ast.Unary(
                line=tok.line,
                col=tok.col,
                offset=tok.offset,
                end=operand.end,
                op=tok.text,
                operand=operand,
            )
        return self.parse_postfix()

    def parse_postfix(self):
        expr = self.parse_primary()
        if self.at("is"):
            self.next()
            state = self.next()
            return ast.IsCheck(
                line=expr.line,
                col=expr.col,
                offset=expr.offset,
                end=state.end,
                operand=expr,
                state=state.text,
            )
        return expr

    def parse_primary(self):
        tok = self.next()
        if tok.kind == "NUMBER":
            if self.peek().text == "..":
                self.next()
                hi = self.next()
                return self.node(ast.RangeLit, tok, lo=tok.text, hi=hi.text)
            return self.node(ast.Num, tok, raw=tok.text)
        if tok.kind == "STRING":
            return self.node(ast.Str, tok, value=tok.text.strip('"'))
        if tok.text == "(":
            expr = self.parse_expr()
            self.expect(")", "close the parenthesis with ).")
            return expr
        if tok.text == "[":
            items = []
            if not self.at("]"):
                while True:
                    items.append(self.parse_list_item())
                    if not self.eat(","):
                        break
            self.expect("]", "close the list with ].")
            return self.node(ast.ListLit, tok, items=items)
        if tok.kind == "IDENT":
            parts = [tok.text]
            while self.at("."):
                self.next()
                parts.append(self.next().text)
            if self.at("("):
                return self.parse_call(tok, parts)
            return self.node(ast.Name, tok, parts=tuple(parts))
        self.fail(
            f"unexpected {tok.text!r} in an expression",
            tok,
            "expressions are numbers, names, calls, lists and arithmetic.",
        )

    def parse_list_item(self):
        first = self.peek()
        if first.kind == "IDENT" and self.peek(1).text == ":":
            key = self.next().text
            self.next()
            value = self.parse_expr()
            why = self.parse_why()
            return self.node(ast.Pair, first, key=key, value=value, why=why)
        return self.parse_expr()

    def parse_call(self, first: Token, parts) -> ast.Call:
        if ".".join(parts) == "window_total":
            self.fail(
                "window_total(...) is no longer the spelling",
                first,
                "write the total as a block: total of <model>, then "
                "over the mark's window, counting <field>, ..., "
                "excluding <field>, ... .",
                span=len(first.text),
            )
        self.expect("(", "a call takes (.")
        args, kwargs = [], {}
        if not self.at(")"):
            while True:
                if (
                    self.peek().kind == "IDENT"
                    and self.peek(1).text == "="
                    or self.peek().kind == "IDENT"
                    and self.peek(1).text == ":"
                ):
                    key = self.next().text
                    self.next()
                    kwargs[key] = self.parse_expr()
                elif self.peek().kind == "IDENT" and self.peek(1).kind == "IDENT":
                    # keyword form with no separator: over mark.window
                    key = self.next().text
                    kwargs[key] = self.parse_expr()
                else:
                    args.append(self.parse_expr())
                if not self.eat(","):
                    break
        self.expect(")", "close the call with ).")
        return self.node(ast.Call, first, name=".".join(parts), args=args, kwargs=kwargs)


def parse(source: str, path: str) -> ast.FileAst:
    return Parser(source, path).parse_file()
