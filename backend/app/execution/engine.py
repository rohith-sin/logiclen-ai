from .checker import parse_program
from .interpreter import Interpreter
from .source import CodeError
from .trace import CodeProblem, ExecutionResult


def execute(code: str, inputs: dict[str, int | list[int]]) -> ExecutionResult:
    """Run student C code with `inputs` already declared, and record every step.

    The same code and inputs always give the same result.
    """
    try:
        program = parse_program(
            code, {name: isinstance(value, list) for name, value in inputs.items()}
        )
        return Interpreter(inputs).run(program.body)
    except CodeError as error:
        problems = error.problems
    except RecursionError:
        problems = [CodeProblem(code="too_complex", message="This code is nested too deeply.")]
    return ExecutionResult(status="code_error", output="", steps=[], code_errors=problems)
