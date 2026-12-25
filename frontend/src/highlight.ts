/** Finds an expression in a line of code, whatever spacing was used. */
export function findSpan(line: string, expression: string | null): [number, number] | null {
  const signs = expression?.replace(/\s+/g, "");
  if (!signs) return null;
  const pattern = [...signs].map((sign) => sign.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("\\s*");
  const match = new RegExp(pattern).exec(line);
  return match && [match.index, match.index + match[0].length];
}
