"""Parses student code and rejects anything the interpreter does not support.

The whole program is checked before any of it runs, so a mistake in a branch that never
executes is still reported, as a compiler would. Nothing is ever corrected.
"""

import re
from dataclasses import dataclass, field

from pycparser import c_ast, c_parser

from .expressions import (
    ARITHMETIC,
    ASSIGNMENTS,
    COMPARISONS,
    CONSTANTS,
    FORMAT,
    LOGICAL,
    STEP_OPERATORS,
    UNARY,
    parse_int,
    parse_string,
    text_of,
)
from .source import CodeError, clean, without_strings
from .trace import CodeProblem

MAX_PROBLEMS = 10

_MAIN = re.compile(r"\bmain\s*\(")
_LOCATION = re.compile(r"^code:(\d+)(?::(\d+))?:\s*(.*)$", re.DOTALL)
_BEFORE = re.compile(r"before: (.+)$", re.DOTALL)
_WRONG_OPERATOR = re.compile(r"=[<>]")

_UNSUPPORTED = {
    "DoWhile": "do-while loops",
    "Switch": "switch statements",
    "Goto": "goto",
    "Label": "labels",
    "TernaryOp": "the ?: operator",
    "Cast": "type casts",
    "StructRef": "structures",
    "CompoundLiteral": "compound literals",
    "Typedef": "typedef",
    "Pragma": "#pragma",
}


@dataclass
class Program:
    body: c_ast.Compound
    # The last value the code prints, such as "max". null if it prints no value.
    answer: str | None


def _place(node) -> tuple[int | None, int | None]:
    coord = getattr(node, "coord", None)
    return (coord.line, coord.column) if coord else (None, None)


def _parse(text: str):
    try:
        return c_parser.CParser().parse(text, "code")
    except (c_parser.ParseError, RecursionError):
        raise
    except Exception as error:  # pycparser trips over some malformed code
        raise c_parser.ParseError("This code cannot be read.") from error


def _syntax_error(code: str, prefix: str, error: Exception) -> CodeProblem:
    location = _LOCATION.match(str(error))
    line, column = None, None
    detail = str(error)
    if location:
        line, detail = int(location[1]), location[3]
        column = int(location[2]) if location[2] else None

    lines = code.split("\n")
    if line is None:
        # pycparser does not always give a place. The error is on the first line that
        # makes the program wrong rather than only unfinished.
        for count in range(1, len(lines) + 1):
            try:
                _parse(prefix + "\n".join(lines[:count]))
            except c_parser.ParseError as partial:
                if "At end of input" not in str(partial):
                    line = count
                    break
    line = min(line or len(lines), len(lines))

    if wrong := _WRONG_OPERATOR.search(without_strings(lines[line - 1])):
        message = f"{wrong[0]} is not a C operator."
        column = wrong.start() + 1
    elif before := _BEFORE.search(detail):
        message = f"Syntax error before {before[1].strip()}. Check this line and the one above it."
    else:
        message = "Syntax error. Check this line and the one above it."
    return CodeProblem(code="syntax_error", message=message, line=line, column=column)


def parse_program(code: str, inputs: dict[str, bool]) -> Program:
    """Check `code`. `inputs` maps each name the problem provides to "is an array"."""
    text, headers = clean(code)
    if not text.strip():
        raise CodeError([CodeProblem(code="syntax_error", message="There is no code to run.")])

    # Students may send only the statements, or a whole program with main.
    whole_program = bool(_MAIN.search(without_strings(text)))
    prefix = "" if whole_program else "void student(void) {\n#line 1\n"
    try:
        tree = _parse(prefix + text + ("" if whole_program else "\n}"))
    except c_parser.ParseError as error:
        raise CodeError([_syntax_error(text, prefix, error)]) from error

    checker = _Checker(inputs, constants=not whole_program or "limits.h" in headers)
    body = checker.check(tree)
    if checker.problems:
        raise CodeError(checker.problems[:MAX_PROBLEMS])
    return Program(body, checker.answer)


@dataclass
class _Effects:
    """Which variables and array elements an expression reads and changes, as written."""

    reads: set[str] = field(default_factory=set)
    writes: set[str] = field(default_factory=set)

    def __or__(self, other: "_Effects") -> "_Effects":
        return _Effects(self.reads | other.reads, self.writes | other.writes)


class _Checker:
    def __init__(self, inputs: dict[str, bool], constants: bool):
        self.inputs = inputs
        self.constants = constants
        self.scopes: list[dict[str, bool]] = [dict(inputs)]
        self.loops = 0
        self.answer: str | None = None
        self.problems: list[CodeProblem] = []

    def problem(self, node, message: str, code: str = "unsupported") -> _Effects:
        line, column = _place(node)
        self.problems.append(CodeProblem(code=code, message=message, line=line, column=column))
        return _Effects()

    # Structure

    def check(self, tree: c_ast.FileAST) -> c_ast.Compound:
        body = c_ast.Compound([])
        for item in tree.ext:
            if not isinstance(item, c_ast.FuncDef):
                self.problem(item, "Declare variables inside main.")
            elif item.decl.name not in ("main", "student"):
                self.problem(item, "Your own functions are not supported yet.")
            else:
                body = item.body
                self.main_header(item)
        # The inputs live in the outermost scope, so redeclaring one is caught.
        self.statements(body)
        return body

    def main_header(self, function: c_ast.FuncDef) -> None:
        params = function.decl.type.args
        if params and not (
            len(params.params) == 1
            and isinstance(params.params[0], c_ast.Typename)
            and getattr(params.params[0].type.type, "names", None) == ["void"]
        ):
            self.problem(function, "main cannot take arguments here.")

    def statements(self, block: c_ast.Compound) -> None:
        for item in block.block_items or []:
            self.statement(item)

    def scoped(self, action) -> None:
        self.scopes.append({})
        action()
        self.scopes.pop()

    def statement(self, node) -> None:
        kind = type(node).__name__
        handler = getattr(self, f"statement_{kind}", None)
        if handler:
            handler(node)
        elif kind in _UNSUPPORTED:
            self.problem(node, f"{_UNSUPPORTED[kind].capitalize()} are not supported."
                         if _UNSUPPORTED[kind].endswith("s") else
                         f"{_UNSUPPORTED[kind]} is not supported.")
        else:
            self.expression(node, statement=True)

    def statement_EmptyStatement(self, node) -> None:
        pass

    def statement_Compound(self, node) -> None:
        self.scoped(lambda: self.statements(node))

    def statement_DeclList(self, node) -> None:
        for declaration in node.decls:
            self.statement_Decl(declaration)

    def statement_If(self, node) -> None:
        self.expression(node.cond)
        self.scoped(lambda: self.statement(node.iftrue))
        if node.iffalse:
            self.scoped(lambda: self.statement(node.iffalse))

    def loop_body(self, node) -> None:
        self.loops += 1
        self.scoped(lambda: self.statement(node.stmt))
        self.loops -= 1

    def statement_While(self, node) -> None:
        self.expression(node.cond)
        self.loop_body(node)

    def statement_For(self, node) -> None:
        def parts() -> None:
            if node.init:
                self.statement(node.init)
            for part in (node.cond, node.next):
                if part:
                    self.expression(part)
            self.loop_body(node)

        self.scoped(parts)

    def statement_Break(self, node) -> None:
        if not self.loops:
            self.problem(node, "break can only be used inside a loop.", "invalid_code")

    def statement_Continue(self, node) -> None:
        if not self.loops:
            self.problem(node, "continue can only be used inside a loop.", "invalid_code")

    def statement_Return(self, node) -> None:
        if node.expr:
            self.expression(node.expr)

    def statement_FuncCall(self, node) -> None:
        name = getattr(node.name, "name", None)
        given = " and ".join(self.inputs)
        if name == "scanf":
            self.problem(node, f"scanf is not needed. {given} already hold the test input.")
        elif name != "printf":
            self.problem(node, f"The function {name or 'used here'} is not supported.")
        else:
            self.printf(node)

    def printf(self, node) -> None:
        args = node.args.exprs if node.args else []
        first = args[0] if args else None
        if not isinstance(first, c_ast.Constant) or first.type != "string":
            self.problem(node, 'printf needs text in quotes first, such as "%d".', "invalid_code")
            return
        text = parse_string(first.value)
        if text is None:
            self.problem(first, "This text has an escape that is not supported.")
            return
        rest = FORMAT.sub("", text)
        if "%" in rest:
            self.problem(first, "printf supports only %d and %i here.")
        needed = sum(1 for match in FORMAT.finditer(text) if not match[1])
        if needed > len(args) - 1:
            self.problem(
                node, f"printf needs {needed} values but has {len(args) - 1}.", "invalid_code"
            )
        self.unordered(node, [self.expression(arg) for arg in args[1:]])
        if needed and not self.problems:
            self.answer = text_of(args[needed])

    # Declarations

    def statement_Decl(self, node) -> None:
        kind = node.type
        is_array = isinstance(kind, c_ast.ArrayDecl)
        base = kind.type if is_array else kind
        if isinstance(base, c_ast.ArrayDecl):
            self.problem(node, "Only one-dimensional arrays are supported.")
        elif isinstance(base, c_ast.PtrDecl):
            self.problem(node, "Pointers are not supported.")
        elif not isinstance(base, c_ast.TypeDecl) or not isinstance(
            base.type, c_ast.IdentifierType
        ):
            self.problem(node, "Only int variables and int arrays are supported.")
        elif node.storage or node.quals or node.funcspec or base.type.names != ["int"]:
            words = " ".join([*node.storage, *node.quals, *base.type.names])
            self.problem(node, f"The type {words} is not supported. Use int.")
        elif is_array:
            self.array_size(node)
            if node.init and not isinstance(node.init, c_ast.InitList):
                self.problem(node, "An array needs its values in { }.", "invalid_code")

        # In C a variable is already visible in its own starting value.
        self.declare(node, is_array)
        if isinstance(node.init, c_ast.InitList):
            if not is_array:
                self.problem(node, "Only arrays can have values in { }.")
            for value in node.init.exprs:
                self.expression(value)
        elif node.init and not is_array:
            self.expression(node.init)

    def array_size(self, node) -> None:
        size = node.type.dim
        if size is None:
            if not node.init:
                self.problem(node, "This array needs a size.", "invalid_code")
            return
        self.expression(size)
        if not isinstance(node.init, c_ast.InitList):
            return
        if not isinstance(size, c_ast.Constant):
            self.problem(
                node, "An array with a variable size cannot have starting values.", "invalid_code"
            )
        elif (count := parse_int(size.value)) is not None and len(node.init.exprs) > count:
            self.problem(node, "This array has more values than its size.", "invalid_code")

    def declare(self, node, is_array: bool) -> None:
        name = node.name
        if len(self.scopes) == 1 and name in self.inputs:
            self.problem(
                node,
                f"{name} is already provided with the test input, so do not declare it.",
                "input_redeclared",
            )
        elif name in self.scopes[-1]:
            self.problem(node, f"{name} is already declared.", "invalid_code")
        elif name in CONSTANTS:
            self.problem(node, f"{name} cannot be used as a variable name.")
        self.scopes[-1][name] = is_array

    # Expressions

    def lookup(self, name: str) -> bool | None:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    def expression(self, node, statement: bool = False) -> _Effects:
        kind = type(node).__name__
        handler = getattr(self, f"expression_{kind}", None)
        if handler:
            return handler(node)
        if kind == "FuncCall":
            if getattr(node.name, "name", None) == "printf":
                return self.problem(node, "The result of printf cannot be used here.")
            self.statement_FuncCall(node)
            return _Effects()
        name = _UNSUPPORTED.get(kind, "this code")
        return self.problem(node, f"{name[0].upper() + name[1:]} "
                            f"{'are' if name.endswith('s') else 'is'} not supported.")

    def expression_Constant(self, node) -> _Effects:
        if node.type == "string":
            return self.problem(node, "Text can only be used as the first part of printf.")
        if node.type != "int":
            return self.problem(node, f"{node.value} is not an int, so it is not supported.")
        if parse_int(node.value) is None:
            return self.problem(node, f"{node.value} does not fit in an int.")
        return _Effects()

    def expression_ID(self, node) -> _Effects:
        is_array = self.lookup(node.name)
        if is_array is None:
            if node.name in CONSTANTS:
                if self.constants:
                    return _Effects()
                return self.problem(
                    node, f"{node.name} needs #include <limits.h>.", "undeclared_variable"
                )
            given = " and ".join(self.inputs)
            return self.problem(
                node,
                f"{node.name} is not declared. This problem gives you {given}.",
                "undeclared_variable",
            )
        if is_array:
            return self.problem(
                node, f"{node.name} is an array. Use an index, such as {node.name}[0]."
            )
        return _Effects(reads={node.name})

    def expression_ArrayRef(self, node) -> _Effects:
        if not isinstance(node.name, c_ast.ID):
            return self.problem(node, "Only one-dimensional arrays are supported.")
        if self.lookup(node.name.name) is None:
            self.expression_ID(node.name)
        elif not self.lookup(node.name.name):
            self.problem(node, f"{node.name.name} is not an array.", "invalid_code")
        before = len(self.problems)
        effects = self.expression(node.subscript)
        if len(self.problems) == before:
            effects = effects | _Effects(reads={text_of(node)})
        return effects

    def expression_BinaryOp(self, node) -> _Effects:
        if node.op not in ARITHMETIC | COMPARISONS | LOGICAL:
            self.problem(node, f"The operator {node.op} is not supported.")
        left, right = self.expression(node.left), self.expression(node.right)
        if node.op not in LOGICAL:  # && and || always finish the left side first
            self.unordered(node, [left, right])
        return left | right

    def expression_UnaryOp(self, node) -> _Effects:
        if node.op not in UNARY:
            return self.problem(node, f"The operator {node.op} is not supported.")
        effects = self.expression(node.expr)
        if node.op in STEP_OPERATORS:
            if name := self.target(node, node.expr):
                effects = effects | _Effects(writes={name})
        return effects

    def expression_Assignment(self, node) -> _Effects:
        if node.op not in ASSIGNMENTS:
            self.problem(node, f"The operator {node.op} is not supported.")
        name = self.target(node, node.lvalue)
        value = self.expression(node.rvalue)
        target = self.expression(node.lvalue)
        # "x = x + 1" is fine. "x = x++" changes x twice, and "a[i] = i++" may use either i.
        if clash := (target.reads | target.writes) & value.writes:
            self.order_problem(node, min(clash))
        elif target.writes & value.reads:
            self.order_problem(node, min(target.writes & value.reads))
        return target | value | _Effects(writes={name} if name else set())

    def expression_ExprList(self, node) -> _Effects:
        effects = _Effects()
        for part in node.exprs:
            effects = effects | self.expression(part)
        return effects

    def target(self, node, target) -> str | None:
        """Return the variable or element being changed, as written."""
        if isinstance(target, c_ast.ID):
            if target.name in CONSTANTS and self.lookup(target.name) is None:
                self.problem(node, f"{target.name} cannot be changed.", "invalid_code")
            return target.name
        if isinstance(target, c_ast.ArrayRef):
            return None if self.problems else text_of(target)
        self.problem(node, "Only a variable or an array element can be changed.", "invalid_code")
        return None

    def unordered(self, node, parts: list[_Effects]) -> None:
        """C does not say which part runs first, so the result would be a guess."""
        for position, part in enumerate(parts):
            for other in parts[:position] + parts[position + 1 :]:
                if clash := part.writes & (other.reads | other.writes):
                    self.order_problem(node, min(clash))
                    return

    def order_problem(self, node, name: str) -> None:
        self.problem(
            node,
            f"{name} is changed and used in the same expression, and C does not define "
            "which happens first.",
            "undefined_order",
        )
