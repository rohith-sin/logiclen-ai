import { expect, test } from "vitest";
import { findSpan } from "./highlight";

test("finds an expression written with other spacing", () => {
  const line = "for (int i = 1; i<n -1; i++)";
  const [from, to] = findSpan(line, "i < n - 1")!;
  expect(line.slice(from, to)).toBe("i<n -1");
  expect(findSpan("if ((a[i]) > max)", "a[i] > max")).toBeNull(); // the line is still marked
  expect(findSpan(line, null)).toBeNull();
});
