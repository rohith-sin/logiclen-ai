import { LoaderCircle, Pause, Play, Volume2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import type { Feedback, FeedbackLanguage } from "../types";

const LANGUAGES: { code: FeedbackLanguage; name: string }[] = [
  { code: "te-IN", name: "Telugu" },
  { code: "ta-IN", name: "Tamil" },
  { code: "hi-IN", name: "Hindi" },
  { code: "en-IN", name: "English" },
];

/** Text whose code is between backticks. */
export function WithCode({ text }: { text: string }) {
  return text.split("`").map((part, index) =>
    index % 2 ? (
      <code key={index} className="rounded bg-raised px-1 py-0.5 font-mono text-[0.92em] whitespace-nowrap">
        {part}
      </code>
    ) : (
      part
    ),
  );
}

interface Props {
  language: FeedbackLanguage;
  onLanguage: (language: FeedbackLanguage) => void;
  load: (language: FeedbackLanguage) => Promise<Feedback>;
}

/** Says one mistake aloud, and shows the words while it does. */
export function Listen({ language, onLanguage, load }: Props) {
  const [clip, setClip] = useState<Feedback | null>(null);
  const [loading, setLoading] = useState(false);
  const [playing, setPlaying] = useState(false);
  const [done, setDone] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const player = useRef<HTMLAudioElement>(null);
  const request = useRef(0);
  const wanted = useRef(false);

  // A clip in another language is never left on screen under the new choice.
  useEffect(() => {
    request.current++;
    setClip(null);
    setLoading(false);
    setPlaying(false);
    setDone(0);
    setError(null);
  }, [language]);
  useEffect(
    () => () => {
      request.current++;
    },
    [],
  );

  const start = () =>
    // A browser may refuse to play after a long wait. The button then plays it.
    player.current?.play().catch(() => setPlaying(false));
  useEffect(() => {
    if (clip && wanted.current) {
      wanted.current = false;
      void start();
    }
  }, [clip]);

  const listen = async () => {
    if (playing) return player.current?.pause();
    if (clip) return void start();
    const mine = ++request.current;
    setLoading(true);
    setError(null);
    try {
      const found = await load(language);
      if (mine !== request.current) return;
      wanted.current = true;
      setClip(found);
    } catch (reason) {
      if (mine === request.current) {
        setError(reason instanceof Error ? reason.message : "This could not be spoken. Try again.");
      }
    } finally {
      if (mine === request.current) setLoading(false);
    }
  };

  const translated = clip && clip.language !== "en-IN";
  return (
    <div className="mt-4">
      <div className="flex flex-wrap items-center gap-2">
        <button className="btn" disabled={loading} onClick={() => void listen()}>
          {loading ? (
            <LoaderCircle size={17} className="animate-spin" aria-hidden />
          ) : playing ? (
            <Pause size={17} aria-hidden />
          ) : clip ? (
            <Play size={17} aria-hidden />
          ) : (
            <Volume2 size={17} aria-hidden />
          )}
          {loading ? "Preparing the voice…" : playing ? "Pause" : clip ? "Play again" : "Hear it explained"}
        </button>
        <select
          aria-label="Language of the spoken explanation"
          className="field w-auto py-2"
          value={language}
          onChange={(event) => onLanguage(event.target.value as FeedbackLanguage)}
        >
          {LANGUAGES.map(({ code, name }) => (
            <option key={code} value={code}>
              {name}
            </option>
          ))}
        </select>
      </div>
      {error && (
        <p role="alert" className="mt-2 text-error">
          {error}
        </p>
      )}
      {clip && (
        <div className="mt-3 max-w-[62ch] overflow-hidden rounded-md border border-line bg-ground">
          <div className="h-1 bg-line" aria-hidden>
            <div className="h-full bg-thinking" style={{ width: `${done * 100}%` }} />
          </div>
          <p lang={clip.language} className="px-4 pt-3 text-[16px] leading-relaxed">
            <WithCode text={clip.text} />
          </p>
          <p className="px-4 pt-1.5 pb-3 text-[13px] text-soft">
            {translated
              ? "Translated and spoken by Sarvam AI. If something sounds wrong, trust the English above."
              : "Spoken by Sarvam AI."}
          </p>
          <audio
            ref={player}
            src={`data:${clip.media_type};base64,${clip.audio}`}
            onPlay={(event) => {
              // Only one explanation speaks at a time.
              document.querySelectorAll("audio").forEach((other) => other !== event.currentTarget && other.pause());
              setPlaying(true);
            }}
            onPause={() => setPlaying(false)}
            onEnded={() => setPlaying(false)}
            onTimeUpdate={({ currentTarget: { currentTime, duration } }) =>
              setDone(duration ? currentTime / duration : 0)
            }
          />
        </div>
      )}
    </div>
  );
}
