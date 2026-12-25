"""Interprets checked student code with C rules and records each step."""

from pycparser import c_ast

from .expressions import (
    COMPARISONS,
    CONSTANTS,
    FORMAT,
    INT_MAX,
    INT_MIN,
    WHOLE_NUMBER,
    parse_int,
    parse_string,
    text_of,
)
from .trace import (
    ArrayAccess,
    Change,
    CodeProblem,
    Comparison,
    Condition,
    ExecutionResult,
    LoopState,
    Step,
)

MAX_STEPS = 5_000
MAX_LOOP_ITERATIONS = 1_000
MAX_ARRAY_SIZE = 100
MAX_OUTPUT = 2_000


class _Stop(Exception):
    """Ends the program early."""

    def __init__(self, node, code: str, message: str, limit: bool = False):
        super().__init__(message)
        self.node, self.code, self.message, self.limit = node, code, message, limit


class _Break(Exception):
    pass


class _Continue(Exception):
    pass


class _Return(Exception):
    pass


class _Box:
    """Holds an int variable. None means it has not been given a value."""

    def __init__(self, value: int | None):
        self.value = value


class Interpreter:
    def __init__(self, inputs: dict[str, int | list[int]], tracing: bool = True):
        # Searching for a counterexample needs many runs but only their results.
        self.tracing = tracing
        self.step_count = 0
        self.work = 0  # steps and loop rounds, a repeatable measure of cost
        self.scopes: list[dict[str, _Box | list]] = [
            {
                name: list(value) if isinstance(value, list) else _Box(value)
                for name, value in inputs.items()
            }
        ]
        self.steps: list[Step] = []
        self.loops: list[LoopState] = []
        self.output = ""
        self.printed: list[int] = []
        self.return_value: int | None = None
        self._clear()

    def run(self, body: c_ast.Compound) -> ExecutionResult:
        self.record(None, "start", None)
        status, problem = "completed", None
        try:
            for item in body.block_items or []:
                self.statement(item)
        except _Return:
            pass
        except _Stop as stop:
            status = "limit_exceeded" if stop.limit else "runtime_error"
            coord = getattr(stop.node, "coord", None)
            problem = CodeProblem(
                code=stop.code,
                message=stop.message,
                line=coord.line if coord else None,
                column=coord.column if coord else None,
            )
        except RecursionError:
            status = "limit_exceeded"
            problem = CodeProblem(code="too_complex", message="This code is nested too deeply.")
        if problem:
            # Keeps what was read or changed just before the program stopped.
            self._append(problem.line, "error", None, error=problem)
        return ExecutionResult(
            status=status,
            output=self.output,
            printed_values=self.printed,
            return_value=self.return_value,
            steps=self.steps,
            code_errors=[],
            runtime_error=problem,
        )

    # Trace

    def _clear(self) -> None:
        self.changes: list[Change] = []
        self.accesses: list[ArrayAccess] = []
        self.comparisons: list[Comparison] = []

    def record(self, node, operation: str, expression: str | None, **extra) -> None:
        if self.step_count >= MAX_STEPS:
            raise _Stop(
                node,
                "step_limit",
                f"The program was stopped after {MAX_STEPS} steps.",
                limit=True,
            )
        self._append(node.coord.line if node else None, operation, expression, **extra)

    def _append(self, line: int | None, operation: str, expression: str | None, **extra) -> None:
        self.step_count += 1
        self.work += 1
        if not self.tracing:
            self._clear()
            return
        visible: dict[str, _Box | list] = {}
        for scope in self.scopes:
            visible.update(scope)
        self.steps.append(
            Step(
                step=len(self.steps),
                line=line,
                operation=operation,
                expression=expression,
                variables={k: v.value for k, v in visible.items() if isinstance(v, _Box)},
                arrays={k: list(v) for k, v in visible.items() if isinstance(v, list)},
                changes=self.changes,
                active_indices=self.accesses,
                loops=[loop.model_copy() for loop in self.loops],
                output_length=len(self.output),
                **extra,
            )
        )
        self._clear()

    # Statements

    def statement(self, node) -> None:
        handler = getattr(self, f"statement_{type(node).__name__}", None)
        if handler:
            handler(node)
        else:
            self.effect(node)

    def effect(self, node) -> None:
        self.value(node)
        if self.changes:
            self.record(node, "assign", text_of(node))
        else:  # such as "max == a[i];", which does nothing
            self.record(node, "evaluate", text_of(node))

    def scoped(self, action) -> None:
        self.scopes.append({})
        try:
            action()
        except _Stop:
            raise  # keep the scope, so the error step shows the variables inside it
        except BaseException:
            self.scopes.pop()
            raise
        self.scopes.pop()

    def statement_EmptyStatement(self, node) -> None:
        pass

    def statement_Compound(self, node) -> None:
        def body() -> None:
            for item in node.block_items or []:
                self.statement(item)

        self.scoped(body)

    def statement_DeclList(self, node) -> None:
        for declaration in node.decls:
            self.statement_Decl(declaration)

    def statement_Decl(self, node) -> None:
        name = node.name
        if isinstance(node.type, c_ast.ArrayDecl):
            values = [self.value(item) for item in node.init.exprs] if node.init else []
            size = self.value(node.type.dim) if node.type.dim else len(values)
            if not 1 <= size <= MAX_ARRAY_SIZE:
                raise _Stop(
                    node,
                    "invalid_array_size",
                    f"The array {name} has size {size}. It must be from 1 to {MAX_ARRAY_SIZE}.",
                )
            # C sets the rest to 0 only when some values are given.
            values += [0 if node.init else None] * (size - len(values))
            self.scopes[-1][name] = values
            self.changes += [
                Change(name=name, index=index, before=None, after=value)
                for index, value in enumerate(values)
                if value is not None
            ]
            text = f"int {name}[{text_of(node.type.dim) if node.type.dim else ''}]"
        else:
            box = self.scopes[-1][name] = _Box(None)
            if node.init:
                self.store(box, name, None, self.value(node.init))
            text = f"int {name}"
        if node.init:
            text += f" = {text_of(node.init)}"
        self.record(node, "declare", text)

    def condition(self, node) -> bool:
        result = self.value(node) != 0
        if not self.tracing:
            self.record(node, "condition", None)
            return result
        text = text_of(node)
        self.record(
            node,
            "condition",
            text,
            condition=Condition(expression=text, result=result, comparisons=self.comparisons),
        )
        return result

    def statement_If(self, node) -> None:
        if self.condition(node.cond):
            self.scoped(lambda: self.statement(node.iftrue))
        elif node.iffalse:
            self.scoped(lambda: self.statement(node.iffalse))

    def statement_While(self, node) -> None:
        self.loop(node, "while", None)

    def statement_For(self, node) -> None:
        def parts() -> None:
            if node.init:
                self.statement(node.init)
            self.loop(node, "for", node.next)

        self.scoped(parts)

    def loop(self, node, kind: str, update) -> None:
        state = LoopState(line=node.coord.line, kind=kind, iteration=0)
        self.loops.append(state)
        while True:
            state.iteration += 1
            self.work += 1
            if node.cond and not self.condition(node.cond):
                break
            if state.iteration > MAX_LOOP_ITERATIONS:
                raise _Stop(
                    node,
                    "loop_limit",
                    f"This loop was stopped after {MAX_LOOP_ITERATIONS} rounds. "
                    "It may never end.",
                    limit=True,
                )
            try:
                self.scoped(lambda: self.statement(node.stmt))
            except _Break:
                break
            except _Continue:
                pass
            if update:
                self.effect(update)
        self.loops.pop()

    def statement_Break(self, node) -> None:
        self.record(node, "break", "break")
        raise _Break

    def statement_Continue(self, node) -> None:
        self.record(node, "continue", "continue")
        raise _Continue

    def statement_Return(self, node) -> None:
        if node.expr:
            self.return_value = self.value(node.expr)
        self.record(node, "return", f"return {text_of(node.expr)}" if node.expr else "return")
        raise _Return

    def statement_FuncCall(self, node) -> None:  # the checker allows only printf
        template, *args = node.args.exprs
        numbers = [self.value(arg) for arg in args]
        values = iter(numbers)
        used = sum(1 for m in FORMAT.finditer(parse_string(template.value)) if not m[1])

        def fill(match) -> str:
            return "%" if match[1] else f"%{match[2]}d" % next(values)

        text = FORMAT.sub(fill, parse_string(template.value))
        if len(self.output) + len(text) > MAX_OUTPUT:
            raise _Stop(
                node, "output_limit", f"The output is longer than {MAX_OUTPUT} characters.",
                limit=True,
            )
        self.output += text
        self.printed += numbers[:used]
        # printf("-1") prints a number too. Digits inside a sentence are not taken for an answer.
        if not used and WHOLE_NUMBER.fullmatch(text) and INT_MIN <= int(text) <= INT_MAX:
            self.printed.append(int(text))
        self.record(node, "output", text_of(node), output=text)

    # Expressions

    def find(self, name: str) -> _Box | list | None:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    def value(self, node) -> int:
        return getattr(self, f"value_{type(node).__name__}")(node)

    def value_Constant(self, node) -> int:
        return parse_int(node.value)

    def value_ID(self, node) -> int:
        box = self.find(node.name)
        if box is None:
            return CONSTANTS[node.name]
        return self.load(node, box, None)

    def value_ArrayRef(self, node) -> int:
        return self.load(node, *self.place(node))

    def value_ExprList(self, node) -> int:
        for part in node.exprs:
            result = self.value(part)
        return result

    def value_BinaryOp(self, node) -> int:
        op = node.op
        left = self.value(node.left)
        if op == "&&":
            return int(left != 0 and self.value(node.right) != 0)
        if op == "||":
            return int(left != 0 or self.value(node.right) != 0)
        right = self.value(node.right)
        if op not in COMPARISONS:
            return self.calculate(node, op, left, right)
        result = {
            "<": left < right,
            "<=": left <= right,
            ">": left > right,
            ">=": left >= right,
            "==": left == right,
            "!=": left != right,
        }[op]
        if self.tracing:
            self.comparisons.append(
                Comparison(
                    expression=text_of(node), left=left, operator=op, right=right, result=result
                )
            )
        return int(result)

    def value_UnaryOp(self, node) -> int:
        op = node.op
        if op in ("++", "--", "p++", "p--"):
            holder, index = self.place(node.expr)
            before = self.load(node.expr, holder, index)
            after = self.calculate(node, op[-1], before, 1)
            self.store(holder, self.name_of(node.expr), index, after)
            return before if op[0] == "p" else after
        value = self.value(node.expr)
        if op == "!":
            return int(value == 0)
        return self.in_range(node, -value) if op == "-" else value

    def value_Assignment(self, node) -> int:
        holder, index = self.place(node.lvalue)
        if node.op == "=":
            value = self.value(node.rvalue)
        else:
            before = self.load(node.lvalue, holder, index)
            value = self.calculate(node, node.op[0], before, self.value(node.rvalue))
        self.store(holder, self.name_of(node.lvalue), index, value)
        return value

    def calculate(self, node, op: str, left: int, right: int) -> int:
        if op == "+":
            result = left + right
        elif op == "-":
            result = left - right
        elif op == "*":
            result = left * right
        else:
            if right == 0:
                raise _Stop(node, "division_by_zero", f"{left} {op} 0 has no answer.")
            quotient = abs(left) // abs(right)  # C drops the fraction, Python rounds down
            if (left < 0) != (right < 0):
                quotient = -quotient
            self.in_range(node, quotient)
            result = quotient if op == "/" else left - quotient * right
        return self.in_range(node, result)

    def in_range(self, node, value: int) -> int:
        if not INT_MIN <= value <= INT_MAX:
            raise _Stop(node, "integer_overflow", f"The result {value} does not fit in an int.")
        return value

    # Memory

    @staticmethod
    def name_of(node) -> str:
        return node.name if isinstance(node, c_ast.ID) else node.name.name

    def place(self, node) -> tuple[_Box | list, int | None]:
        if isinstance(node, c_ast.ID):
            return self.find(node.name), None
        name = node.name.name
        array, index = self.find(name), self.value(node.subscript)
        if not 0 <= index < len(array):
            self.accesses.append(ArrayAccess(array=name, index=index, access="invalid", value=None))
            raise _Stop(
                node,
                "index_out_of_bounds",
                f"{name}[{index}] does not exist. {name} has indexes 0 to {len(array) - 1}.",
            )
        return array, index

    def load(self, node, holder: _Box | list, index: int | None) -> int:
        name = self.name_of(node)
        value = holder.value if index is None else holder[index]
        if index is not None and self.tracing:
            self.accesses.append(
                ArrayAccess(array=name, index=index, access="read", value=value)
            )
        if value is None:
            label = name if index is None else f"{name}[{index}]"
            raise _Stop(
                node, "uninitialised_variable", f"{label} is used before it is given a value."
            )
        return value

    def store(self, holder: _Box | list, name: str, index: int | None, value: int) -> None:
        if index is None:
            before, holder.value = holder.value, value
        else:
            before, holder[index] = holder[index], value
            self.accesses.append(
                ArrayAccess(array=name, index=index, access="write", value=value)
            )
        self.changes.append(Change(name=name, index=index, before=before, after=value))
