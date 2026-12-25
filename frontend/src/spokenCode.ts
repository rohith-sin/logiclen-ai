/**
 * Finds a place where speech recognition may have changed an expression.
 *
 * "a of i" is often heard as "If i". It could also really have been "if i", which is a
 * different idea, so nothing is changed here: the student is asked which one they said.
 */
export interface Doubt {
  /** The words and what follows, so that an answer counts for this place only. */
  id: string;
  start: number;
  heard: string;
  other: string;
}

const DOUBTFUL = /(?<![\p{L}\p{M}\p{N}])(?:if|of|off|half|half of)\s+([ijk]|mid)(?![\p{L}\p{M}\p{N}'’])/giu;

export function findDoubt(text: string, kept: string[] = []): Doubt | null {
  for (const match of text.matchAll(DOUBTFUL)) {
    const [heard, index] = match;
    const start = match.index;
    const before = text.slice(0, start);
    const after = text.slice(start + heard.length);
    const id = heard + after.slice(0, 15);
    if (kept.includes(id)) continue;
    if (/(^|[^\p{L}\p{M}])a\s+$/iu.test(before)) continue; // really "a of i"
    if (/\b(index|value|element|position)\s+$/i.test(before)) continue; // "value of i"
    if (/^\s*(is|equals?|goes|reaches|becomes|=|<|>|!)/i.test(after)) continue; // "if i is less"
    return { id, start, heard, other: `a of ${index!.toLowerCase()}` };
  }
  return null;
}

export const settle = (text: string, { start, heard, other }: Doubt) =>
  text.slice(0, start) + other + text.slice(start + heard.length);
