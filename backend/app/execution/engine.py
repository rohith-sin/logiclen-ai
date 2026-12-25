from .checker import Program, parse_program
from .interpreter import Interpreter
from .source import CodeError
from .trace import CodeProblem, ExecutionResult

Inputs = dict[str, int | list[int]]


def prepare(code: str, inputs: Inputs) -> Program:
    """Check code once, so that it can run on many inputs. Raises CodeError."""
    try:
        return parse_program(
            code, {name: isinstance(value, list) for name, value in inputs.items()}
        )
    except RecursionError:
        raise CodeError(
            [CodeProblem(code="too_complex", message="This code is nested too deeply.")]
        ) from None


def run(program: Program, inputs: Inputs) -> ExecutionResult:
    """Run checked code and record every step."""
    return Interpreter(inputs).run(program.body)


def run_quickly(program: Program, inputs: Inputs) -> tuple[ExecutionResult, int]:
    """Run checked code without recording steps. Also return how much work it took."""
    interpreter = Interpreter(inputs, tracing=False)
    return interpreter.run(program.body), interpreter.work


def execute(code: str, inputs: Inputs) -> ExecutionResult:
    """Run student C code with `inputs` already declared, and record every step.

    The same code and inputs always give the same result.
    """
    try:
        return run(prepare(code, inputs), inputs)
    except CodeError as error:
        return ExecutionResult(
            status="code_error",
            output="",
            printed_values=[],
            steps=[],
            code_errors=error.problems,
        )
