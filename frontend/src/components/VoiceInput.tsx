import { Mic, Square } from "lucide-react";
import { useState } from "react";
import { LANGUAGES } from "../content";
import { getChoices, setChoices } from "../progress";
import type { LanguageCode } from "../types";
import { MAX_SECONDS, useRecorder } from "../useRecorder";
import { Waveform } from "./Waveform";

interface Props {
  disabled: boolean;
  onAudio: (audio: Blob, language: string) => void;
  onError: (message: string) => void;
}

export function VoiceInput({ disabled, onAudio, onError }: Props) {
  const [language, setLanguage] = useState<string>(() => getChoices().speak);
  const { recording, seconds, analyser, start, stop } = useRecorder(
    (audio) => onAudio(audio, language),
    onError,
  );

  // A muted or wrong microphone is noticed while speaking, not after sending silence.
  const [sound, setSound] = useState(false);

  if (recording) {
    return (
      <div className="space-y-2">
        <div className="flex h-14 items-center gap-3 rounded-md border border-thinking/60 bg-ground px-3">
          {analyser && <Waveform analyser={analyser} onSound={() => setSound(true)} />}
          <span className="w-20 shrink-0 text-right text-soft tabular-nums">
            {seconds} of {MAX_SECONDS} s
          </span>
          <button className="btn border-edge" onClick={stop}>
            <Square size={14} fill="currentColor" aria-hidden /> Stop
          </button>
        </div>
        <p role="status" className="text-warning">
          {analyser && !sound && seconds >= 3
            ? "No sound is reaching LogicLens. Check that the right microphone is on."
            : ""}
        </p>
      </div>
    );
  }
  return (
    <div className="flex min-h-14 flex-wrap items-center gap-2">
      <button
        className="btn"
        disabled={disabled}
        onClick={() => {
          setSound(false);
          void start();
        }}
      >
        <Mic size={17} className="text-thinking" aria-hidden /> Speak
      </button>
      <label className="flex items-center gap-2 text-soft">
        in
        <select
          className="rounded-md border border-line bg-ground px-2 py-2 text-ink"
          value={language}
          disabled={disabled}
          onChange={(event) => {
            setLanguage(event.target.value);
            setChoices({ speak: event.target.value as LanguageCode });
          }}
        >
          {LANGUAGES.map(({ code, mixed }) => (
            <option key={code} value={code}>
              {mixed}
            </option>
          ))}
          <option value="">Detect for me</option>
        </select>
      </label>
      <span className="text-soft">or type below</span>
    </div>
  );
}
