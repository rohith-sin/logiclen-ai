import examples from "./fixtures/examples.json";
import type { LanguageCode, Logic, Version } from "./types";

/** Each version keeps its name and colour everywhere. */
export const VERSIONS: Record<Version, { name: string; text: string; rule: string }> = {
  expected: { name: "Expected logic", text: "text-expected", rule: "border-expected" },
  intended: { name: "Your thinking", text: "text-thinking", rule: "border-thinking" },
  code: { name: "Your code", text: "text-code", rule: "border-code" },
};

/** Every language that Sarvam can write down, read and speak. The README says how each was tested. */
export const LANGUAGES: { code: LanguageCode; name: string; mixed: string }[] = [
  { code: "te-IN", name: "Telugu", mixed: "Telugu, Telugu-English" },
  { code: "ta-IN", name: "Tamil", mixed: "Tamil, Tamil-English" },
  { code: "hi-IN", name: "Hindi", mixed: "Hindi, Hindi-English" },
  { code: "kn-IN", name: "Kannada", mixed: "Kannada, Kannada-English" },
  { code: "ml-IN", name: "Malayalam", mixed: "Malayalam, Malayalam-English" },
  { code: "mr-IN", name: "Marathi", mixed: "Marathi, Marathi-English" },
  { code: "bn-IN", name: "Bengali", mixed: "Bengali, Bengali-English" },
  { code: "gu-IN", name: "Gujarati", mixed: "Gujarati, Gujarati-English" },
  { code: "pa-IN", name: "Punjabi", mixed: "Punjabi, Punjabi-English" },
  { code: "od-IN", name: "Odia", mixed: "Odia, Odia-English" },
  { code: "en-IN", name: "English", mixed: "English" },
];

export const isLanguage = (code: string): code is LanguageCode =>
  LANGUAGES.some((language) => language.code === code);

export interface Example {
  explanation: string;
  code: string;
  /** What Sarvam 105B really answered for this explanation. Used only when it cannot answer now. */
  savedLogic: Logic;
  /** Sarvam has not read this one yet. A person wrote its logic, and the screen says so. */
  writtenByHand?: boolean;
}

/** For each problem, a student with the right idea whose code has one mistake. */
export const EXAMPLES = examples as unknown as Record<string, Example>;
