import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import fixtures from "../fixtures/replays.json";
import problems from "../fixtures/problems.json";
import { HOLD } from "../playback";
import type { Finding, Input, Problem, Replay } from "../types";
import { Visualiser } from "./Visualiser";

const replays = fixtures as unknown as Record<keyof typeof fixtures, Replay>;
const stop = replays.example.splits[0]!.frame;
const last = replays.example.frames.length - 1;
const finding = (kind: Finding["kind"], a: number[]) => ({ kind, input: { a } }) as Finding;

beforeEach(() => vi.useFakeTimers());
afterEach(() => vi.useRealTimers());

const settle = () => act(async () => void (await vi.advanceTimersByTimeAsync(0)));
const moments = async (count: number, speed = 1) => {
  // One at a time, because each moment starts the clock for the next.
  for (let i = 0; i < count; i++) {
    await act(async () => void (await vi.advanceTimersByTimeAsync(HOLD / speed)));
  }
};
const button = (name: string | RegExp) => screen.getByRole<HTMLButtonElement>("button", { name });
const at = () => Number(screen.getByRole<HTMLInputElement>("slider").value);
const panel = (name: string) => within(screen.getByRole("region", { name }));

async function open(load = vi.fn(async (_: Input) => replays.example), findings = [finding("implementation", [1, 2])]) {
  const props = { problem: problems[0] as unknown as Problem, testInput: { a: [3, 5, 2, 9] }, findings, load };
  const view = render(<Visualiser {...props} watch={0} />);
  await settle();
  return { load, watch: () => view.rerender(<Visualiser {...props} watch={1} />) };
}

test("plays to the difference, stops, explains it, and then goes on to the end", async () => {
  await open();
  expect(at()).toBe(0);
  fireEvent.click(button("Play"));
  await moments(stop + 5);
  expect(at()).toBe(stop);
  expect(button("Play")).toBeTruthy(); // it paused itself
  expect(screen.getByText("Your loop stops before the final element.")).toBeTruthy();
  expect(screen.getByText(/index 3 is skipped because i < n - 1 is 3 < 3/)).toBeTruthy();
  expect(panel("Your code").getByText("skipped")).toBeTruthy();
  expect(panel("Your thinking").queryByText("skipped")).toBeNull();
  expect(panel("Your thinking").getByText("was 5")).toBeTruthy();

  fireEvent.click(button("Play"));
  await moments(last);
  expect(at()).toBe(last);
  expect(panel("Your code").getByText("Expected 9")).toBeTruthy();
  expect(panel("Your thinking").getByText("Matches")).toBeTruthy();
});

test("pause, step, rewind, restart and jump", async () => {
  await open();
  fireEvent.click(button("Play"));
  await moments(3);
  fireEvent.click(button("Pause"));
  await moments(5);
  expect(at()).toBe(3);
  fireEvent.click(button("Next step"));
  fireEvent.click(button("Next step"));
  expect(at()).toBe(5);
  fireEvent.click(button("Previous step"));
  expect(at()).toBe(4);
  fireEvent.click(button("Jump to the difference"));
  expect(at()).toBe(stop);
  fireEvent.change(screen.getByRole("slider"), { target: { value: "2" } });
  expect(at()).toBe(2);
  expect(screen.queryByText("skipped")).toBeNull(); // rewinding takes the mistake away again
  fireEvent.click(button("Restart"));
  expect(at()).toBe(0);
  expect(button("Previous step").disabled).toBe(true);
});

test("speed can change while playing", async () => {
  await open();
  fireEvent.click(button("2x"));
  fireEvent.click(button("Play"));
  await moments(4, 2);
  expect(at()).toBe(4);
  fireEvent.click(button("0.5x"));
  await moments(1, 1);
  expect(at()).toBe(4);
  await moments(1, 1);
  expect(at()).toBe(5);
});

test("keyboard shortcuts work inside, but not while typing an input", async () => {
  await open();
  const region = screen.getByRole("region", { name: "Watch all three run" });
  const press = (key: string, on: Element = region) => fireEvent.keyDown(on, { key });
  press("ArrowRight");
  press("ArrowRight");
  press("ArrowLeft");
  expect(at()).toBe(1);
  press("d");
  expect(at()).toBe(stop);
  press("End");
  expect(at()).toBe(last);
  press("Home");
  press(" ");
  expect(button("Pause")).toBeTruthy();
  press(" ");
  press("d", screen.getByLabelText("Custom input"));
  expect(at()).toBe(0);
  press("f");
  expect(button("Leave full screen")).toBeTruthy();
  press("Escape");
  expect(button("Full screen")).toBeTruthy();
});

test("switching the input while playing starts the new one, and shows only its data", async () => {
  const load = vi.fn(async (input: Input) => (input.a[0] === 4 ? replays.same : replays.example));
  await open(load);
  fireEvent.click(button("Play"));
  await moments(3);
  fireEvent.change(screen.getByLabelText("Custom input"), { target: { value: "4, 4" } });
  fireEvent.click(button("Run it"));
  expect(screen.queryByRole("slider")).toBeNull(); // nothing old is shown meanwhile
  await settle();
  expect(load).toHaveBeenLastCalledWith({ a: [4, 4] });
  expect(at()).toBe(0);
  expect(button("Play")).toBeTruthy();
  expect(screen.getByText("Now replaying [4, 4]: your custom input.")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Jump to the difference" })).toBeNull();
  fireEvent.click(button(/Your test input/));
  await settle();
  expect(load.mock.calls.filter(([input]) => input.a[0] === 3)).toHaveLength(1); // kept from before
});

test("a slow answer for an old input never replaces the new one", async () => {
  const waiting: Record<number, (replay: Replay) => void> = {};
  const load = vi.fn((input: Input) => new Promise<Replay>((resolve) => (waiting[input.a[0]!] = resolve)));
  await open(load);
  fireEvent.click(button(/Simplest failing input/));
  await act(async () => waiting[1]!(replays.error));
  await act(async () => waiting[3]!(replays.example));
  expect(screen.getByText(/ready to run on \[7\]/)).toBeTruthy();
});

test("starts with the failing input when the student's own does not show the mistake", async () => {
  const load = vi.fn(async (input: Input) => (input.a[0] === 3 ? replays.same : replays.error));
  await open(load);
  await settle();
  expect(load.mock.calls).toEqual([[{ a: [3, 5, 2, 9] }], [{ a: [1, 2] }]]);
  expect(screen.getByText(/this one was chosen to show the mistake/)).toBeTruthy();
});

test("both mistakes stop the playback, one after the other", async () => {
  await open(vi.fn(async () => replays.both), [finding("conceptual", [1]), finding("implementation", [1, 2])]);
  const stops = replays.both.splits.map((split) => split.frame);
  fireEvent.click(button("Play"));
  await moments(30);
  expect(at()).toBe(stops[0]);
  if (stops[1] !== stops[0]) {
    fireEvent.click(button("Play"));
    await moments(30);
    expect(at()).toBe(stops[1]);
  }
});

test("a runtime error is shown in words", async () => {
  await open(vi.fn(async () => replays.error));
  fireEvent.click(button("Jump to the difference"));
  expect(panel("Your code").getByText("Stopped with an error")).toBeTruthy();
  expect(panel("Your code").getByText(/a\[1\] does not exist/)).toBeTruthy();
});

test("a failed request can be tried again", async () => {
  const load = vi.fn(async (_: Input): Promise<Replay> => replays.example).mockRejectedValueOnce(new Error("Try again in 9 s."));
  await open(load);
  expect(screen.getByRole("alert").textContent).toContain("Try again in 9 s.");
  fireEvent.click(button("Try again"));
  await settle();
  expect(at()).toBe(0);
});

test("the report's button plays from the start", async () => {
  const { watch } = await open();
  watch();
  await moments(2);
  expect(at()).toBe(2);
  expect(document.activeElement).toBe(button("Pause"));
});
