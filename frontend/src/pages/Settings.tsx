import { useState } from "react";
import { LANGUAGES } from "../content";
import { getChoices, setChoices, type Choices, type Progress } from "../progress";
import type { LanguageCode } from "../types";
import { Clear } from "./MistakeMemory";

export function Settings({ progress }: { progress: Progress }) {
  const [choices, set] = useState(getChoices);
  const change = (next: Partial<Choices>) => {
    setChoices(next);
    set(getChoices());
  };
  return (
    <div className="page space-y-9 *:max-w-[52rem]">
      <h1 className="text-3xl font-semibold tracking-tight">Settings</h1>
      <section aria-labelledby="language-title" className="space-y-5">
        <h2 id="language-title" className="text-xl font-semibold">
          Languages
        </h2>
        <label className="grid gap-x-8 gap-y-1.5 sm:grid-cols-[1fr_16rem] sm:items-center">
          <span>
            You explain in
            <span className="block text-[13px] text-soft">English words such as loop and index can stay in English.</span>
          </span>
          <select className="field" value={choices.speak} onChange={(event) => change({ speak: event.target.value as LanguageCode })}>
            {LANGUAGES.map(({ code, mixed }) => (
              <option key={code} value={code}>
                {mixed}
              </option>
            ))}
            <option value="">Detect for me</option>
          </select>
        </label>
        <label className="grid gap-x-8 gap-y-1.5 sm:grid-cols-[1fr_16rem] sm:items-center">
          <span>
            Mistakes are explained aloud in
            <span className="block text-[13px] text-soft">After you speak, LogicLens replies in the language it heard.</span>
          </span>
          <select className="field" value={choices.hear} onChange={(event) => change({ hear: event.target.value as LanguageCode })}>
            {LANGUAGES.map(({ code, name }) => (
              <option key={code} value={code}>
                {name}
              </option>
            ))}
          </select>
        </label>
      </section>
      <section aria-labelledby="data-title">
        <h2 id="data-title" className="text-xl font-semibold">
          Your data
        </h2>
        <p className="mt-2 max-w-[64ch]">
          You are a guest, so your progress stays in this browser. LogicLens keeps the date, the problem, the result and
          the kind of mistake for each attempt. It does not keep your code, your explanation or your recordings.
        </p>
        <p className="mt-2 text-soft tabular-nums">
          {progress.attempts.length} {progress.attempts.length === 1 ? "attempt" : "attempts"} stored.
        </p>
        {progress.attempts.length > 0 && (
          <div className="mt-5">
            <Clear />
          </div>
        )}
      </section>
    </div>
  );
}
