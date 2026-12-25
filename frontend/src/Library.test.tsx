import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, test } from "vitest";
import { EXAMPLES } from "./content";
import { FAMILIES } from "./families";
import list from "./fixtures/problems.json";
import { Library } from "./pages/Library";
import { progressOf, type Attempt } from "./progress";
import type { Problem } from "./types";

const problems = list as unknown as Problem[];
const attempt = (problem: string, solved: boolean): Attempt => ({
  id: problem + solved, problem, at: "2026-12-25T10:00:00.000Z", day: "2026-12-25", solved, explained: solved,
  passed: 1, tested: 2, mistakes: solved ? [] : [{ kind: "implementation", area: "loop", cause: "Stops early." }],
});
const show = (attempts: Attempt[] = []) => {
  const progress = progressOf(attempts, problems.length, "2026-12-25");
  render(<Library page problems={problems} error={null} onRetry={() => {}} progress={progress} />);
  return userEvent.setup();
};
const titles = () => screen.queryAllByRole("link").map((link) => link.getAttribute("aria-label")!.replace(/^Solve | again$/g, ""));
const status = () => screen.getByRole("status").textContent;
afterEach(cleanup);

test("every problem is listed once, in its concept, easier ones first", () => {
  show();
  expect(titles().sort()).toEqual(problems.map(({ title }) => title).sort());
  const group = within(screen.getByRole("region", { name: "Largest and smallest" }));
  expect(group.getAllByRole("heading", { level: 3 }).map((h) => h.textContent)).toEqual([
    "Largest Element in an Array", "Smallest Element in an Array", "Second-Largest Distinct Element",
  ]);
  expect(status()).toBe("10 problems");
});

test("counts come only from real attempts", () => {
  show([attempt("sum-of-array", false), attempt("sum-of-array", true), attempt("count-even", false)]);
  expect(screen.getByText(/^1 of 10 solved/)).toBeTruthy();
  expect(screen.getByRole("button", { name: /Totals and counting 1 of 3 solved/ })).toBeTruthy();
  expect(screen.getByRole("button", { name: /Searching 0 of 3 solved/ })).toBeTruthy();
  const row = (name: string) => within(screen.getByRole("heading", { name }).closest("li")!);
  expect(row("Sum of an Array").getByText("Solved")).toBeTruthy();
  expect(row("Sum of an Array").getByRole("link", { name: "Solve Sum of an Array again" })).toBeTruthy();
  expect(row("Count Even Numbers").getByText("Tried, not solved yet")).toBeTruthy();
  expect(row("Linear Search").getByText("Not started")).toBeTruthy();
});

test("a problem that is no longer in the list is not counted", () => {
  show([attempt("removed-problem", true)]);
  expect(screen.getByText(/^0 of 10 solved/)).toBeTruthy();
});

test("search and filters work together and can be cleared", async () => {
  const user = show([attempt("count-even", true)]);
  await user.type(screen.getByRole("searchbox", { name: "Search problems" }), "COUNT");
  expect(titles()).toEqual(expect.arrayContaining(["Count Even Numbers", "Count Occurrences"]));
  await user.selectOptions(screen.getByRole("combobox", { name: "Status" }), "Solved");
  expect(titles()).toEqual(["Count Even Numbers"]);
  expect(status()).toBe("Showing 1 of 10 problems");
  await user.selectOptions(screen.getByRole("combobox", { name: "Difficulty" }), "Hard");
  expect(titles()).toEqual([]);
  expect(screen.getByText(/No problem matches/)).toBeTruthy();
  await user.click(screen.getByRole("button", { name: "Clear filters" }));
  expect(document.activeElement).toBe(screen.getByRole("searchbox"));
  expect(titles()).toHaveLength(10);
});

test("a concept is chosen and released with the same button", async () => {
  const user = show();
  const sorting = screen.getByRole("button", { name: /^Sorting/ });
  await user.click(sorting);
  expect(sorting.getAttribute("aria-pressed")).toBe("true");
  expect(titles()).toEqual(["Bubble Sort"]);
  await user.click(sorting);
  expect(titles()).toHaveLength(10);
});

test("every problem has an example and a kind that can be drawn", () => {
  for (const { id, shape } of problems) {
    expect(EXAMPLES[id], id).toBeTruthy();
    expect(FAMILIES[shape], shape).toBeTruthy();
  }
});
