"""The interpreter must do what GCC does.

Only programs from `c_programs.py` are compiled, never a student's. GCC's own checks stop a
program at a wrong index, an overflow or a division by zero, where plain C has no defined
result. The interpreter must stop at the same place with the same output so far.
"""

import os
import shutil
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import cache

import pytest
from c_programs import INPUTS, WRITTEN, generated, harness

from app.execution import execute

GCC = shutil.which("gcc")
PROGRAMS = {**WRITTEN, **generated()}
CASES = [(name, tuple(a)) for name in PROGRAMS for a in INPUTS]
ERRORS = {
    "index_out_of_bounds": "heap-buffer-overflow",
    "division_by_zero": "division by zero",
    "integer_overflow": "cannot be represented",
}


@cache
def interpreted(name, a):
    result = execute(PROGRAMS[name], {"a": list(a), "n": len(a)})
    assert result.status != "code_error", (name, PROGRAMS[name], result.code_errors)
    return result


def test_the_interpreter_accepts_every_program_and_meets_every_kind_of_end():
    """Runs without GCC, so a program that proves nothing is noticed on any computer."""
    ends = Counter()
    for name, a in CASES:
        result = interpreted(name, a)
        ends[result.runtime_error.code if result.runtime_error else result.status] += 1
    assert ends["completed"] > 1000
    assert all(ends[code] >= 5 for code in ERRORS), ends


@pytest.fixture(scope="module")
def compiled(tmp_path_factory):
    if not GCC:
        assert not os.environ.get("REQUIRE_GCC"), "GCC is required here but was not found"
        pytest.skip("GCC is not installed; GitHub Actions runs this test")
    folder = tmp_path_factory.mktemp("gcc")
    source, program = folder / "programs.c", folder / "programs"
    source.write_text(harness(PROGRAMS.values()), encoding="utf-8")
    subprocess.run(
        [GCC, "-std=c11", "-O0", "-w", "-fsanitize=address,undefined",
         "-fno-sanitize-recover=all", str(source), "-o", str(program)],
        check=True, timeout=300,
    )
    return program


def test_same_output_and_same_end_as_gcc(compiled):
    numbers = {name: number for number, name in enumerate(PROGRAMS)}

    def difference(case):
        name, a = case
        ours = interpreted(name, a)
        command = [str(compiled), str(numbers[name]), *map(str, a)]
        try:
            real = subprocess.run(command, capture_output=True, text=True, timeout=5)
        except subprocess.TimeoutExpired:
            return None if ours.status == "limit_exceeded" else (name, a, "GCC never ends", ours.status)
        if ours.status == "completed":
            same = real.returncode == 0
        elif ours.status == "runtime_error":
            # C does not fix which side of a sum runs first, so in a random program with two
            # errors GCC may meet the other one.
            errors = ERRORS.values() if name not in WRITTEN else [ERRORS[ours.runtime_error.code]]
            same = real.returncode != 0 and any(error in real.stderr for error in errors)
        else:
            same = False
        if same and real.stdout == ours.output:
            return None
        return name, a, PROGRAMS[name], ours.output, real.stdout, ours.runtime_error, real.stderr[:300]

    with ThreadPoolExecutor(4) as pool:
        wrong = [found for found in pool.map(difference, CASES) if found]
    print(f"{len(CASES)} runs of {len(PROGRAMS)} programs compared with GCC")
    assert not wrong, f"{len(wrong)} of {len(CASES)} runs differ, first: {wrong[:3]}"
