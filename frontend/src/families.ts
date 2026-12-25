import type { Shape } from "./types";

/** How the runs of each kind of algorithm are drawn. A new kind needs one line here. */
interface Family {
  /** It reads the array from one end to the other. */
  inOrder: boolean;
  /** It has to read every element, so it never stops early with a right answer. */
  readsAll: boolean;
  result: "value" | "position" | "array";
}

export const FAMILIES: Record<Shape, Family> = {
  scan: { inOrder: true, readsAll: true, result: "value" },
  collect: { inOrder: true, readsAll: true, result: "value" },
  find: { inOrder: true, readsAll: false, result: "position" },
  two_best: { inOrder: true, readsAll: true, result: "value" },
  halving: { inOrder: false, readsAll: false, result: "position" },
  sort: { inOrder: false, readsAll: false, result: "array" },
};

export const sorts = (shape: Shape) => FAMILIES[shape].result === "array";

/** Whether it keeps a range of the array and makes it smaller. */
export const narrows = (shape: Shape) => !FAMILIES[shape].inOrder && FAMILIES[shape].result === "position";
