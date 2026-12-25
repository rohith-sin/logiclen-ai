import { expect, test } from "vitest";
import problems from "./fixtures/problems.json";
import { fieldsOf, parseFields, parseInput, showInput } from "./parseInput";
import type { Problem } from "./types";

test.each([
  ["3, 5, 2, 9", [3, 5, 2, 9]],
  ["[3 5]", [3, 5]],
  [" -7,+2 ", [-7, 2]],
])("reads %s", (text, numbers) => expect(parseInput(text)).toEqual(numbers));

test.each(["", "[]", "1, two", "1.5", "3000000000", Array(31).fill(1).join(",")])(
  "explains what is wrong with %s",
  (text) => expect(typeof parseInput(text)).toBe("string"),
);

test("every example of every problem can be typed in again", () => {
  for (const problem of problems as unknown as Problem[]) {
    for (const input of [problem.example, ...problem.more_examples.map((e) => e.input)]) {
      expect(parseFields(problem, fieldsOf(problem, input as never))).toEqual(input);
      expect(showInput(input as never)).not.toMatch(/undefined|object/);
    }
  }
});

test("each problem has its own limits", () => {
  const [, , second, binary, bubble] = problems as unknown as Problem[];
  expect(parseFields(second!, { a: "1001" })).toBe("Use numbers from -1000 to 1000.");
  expect(parseFields(binary!, { a: "1 1", target: "1" })).toMatch(/no repeats/);
  expect(parseFields(binary!, { a: "1 2", target: "1 2" })).toBe("Target: enter one number.");
  expect(parseFields(bubble!, { a: Array(11).fill(1).join() })).toBe("Enter up to 10 numbers.");
});
