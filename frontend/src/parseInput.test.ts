import { expect, test } from "vitest";
import { parseInput } from "./parseInput";

test.each([
  ["3, 5, 2, 9", [3, 5, 2, 9]],
  ["[3 5]", [3, 5]],
  [" -7,+2 ", [-7, 2]],
])("reads %s", (text, numbers) => expect(parseInput(text)).toEqual(numbers));

test.each(["", "[]", "1, two", "1.5", "3000000000", Array(31).fill(1).join(",")])(
  "explains what is wrong with %s",
  (text) => expect(typeof parseInput(text)).toBe("string"),
);
