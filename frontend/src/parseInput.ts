const LIMIT = 30;

/** Read "3, 5, 2, 9" or "[3 5 2 9]". Returns the numbers or a message to show. */
export function parseInput(text: string): number[] | string {
  const parts = text.replace(/^\s*\[|\]\s*$/g, "").split(/[\s,]+/).filter(Boolean);
  if (parts.length === 0) return "Enter at least one number.";
  if (parts.length > LIMIT) return `Enter up to ${LIMIT} numbers.`;
  const wrong = parts.find((part) => !/^[-+]?\d+$/.test(part));
  if (wrong) return `"${wrong}" is not a whole number.`;
  const numbers = parts.map(Number);
  if (numbers.some((n) => n < -(2 ** 31) || n > 2 ** 31 - 1)) return "A number is too big for a C int.";
  return numbers;
}
