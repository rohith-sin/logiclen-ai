import { expect, test } from "vitest";
import { findDoubt, settle } from "./spokenCode";

test("a misheard expression is asked about, and changed only if the student says so", () => {
  // What Saaras really returned for "a of i, max కంటే చిన్నది అయితే".
  const text = "index 1 నుండి loop run చేస్తాను. If i, max కంటే చిన్నది అయితే";
  const doubt = findDoubt(text)!;
  expect(doubt).toMatchObject({ heard: "If i", other: "a of i" });
  const fixed = settle(text, doubt);
  expect(fixed).toBe("index 1 నుండి loop run చేస్తాను. a of i, max కంటే చిన్నది అయితే");
  expect(findDoubt(fixed)).toBeNull();
  // "If i" was right: the words stay, and only a different place is asked about again.
  expect(findDoubt(text, [doubt.id])).toBeNull();
  expect(findDoubt(`${text}. of mid, target`, [doubt.id])).toMatchObject({ other: "a of mid" });
});

test.each([
  "a of i, max కంటే పెద్దది అయితే",
  "If a of i is greater than max, set max to a of i.",
  "If i is less than n, go on.",
  "I print the value of i.",
  "अगर a of mid target से छोटा है",
  "First element ni max ga teesukunta.",
  "half it, if it is larger",
])("clear speech is left alone: %s", (text) => expect(findDoubt(text)).toBeNull());
