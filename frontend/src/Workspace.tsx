import { ArrowLeft, LoaderCircle, PanelLeftClose, PanelLeftOpen, ScanSearch } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import * as api from "./api";
import type { Focus } from "./components/CodeEditor";
import { CodePanel, namesOf } from "./components/CodePanel";
import { Logo } from "./components/Logo";
import { Progress } from "./components/Progress";
import { ReportView } from "./components/ReportView";
import { ThinkingPanel, type ThinkingTask } from "./components/ThinkingPanel";
import { EXAMPLES, isLanguage } from "./content";
import { drafts } from "./drafts";
import { showInput } from "./parseInput";
import { addIdeas, attemptFrom, getChoices, record, setChoices, type Gain } from "./progress";
import type { CodeProblem, Execution, LanguageCode, Finding, Input, Logic, MistakeIdeas, Problem, Report } from "./types";

const messageOf = (error: unknown) =>
  error instanceof api.ApiError ? error.message : "Something went wrong. Try again.";
const wait = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));
const hasCode = (code: string) => code.replace(/\/\/.*|\/\*[\s\S]*?\*\//g, "").trim() !== "";

interface Props {
  problem: Problem;
  /** How many problems there are. */
  problems: number;
  startWithExample: boolean;
  onLeave: () => void;
}

export function Workspace({ problem, problems, startWithExample, onLeave }: Props) {
  const example = EXAMPLES[problem.id];
  const [kept] = useState(() => (startWithExample ? undefined : drafts.get(problem.id)));
  const [explanation, setExplanation] = useState(kept?.explanation ?? "");
  const [heard, setHeard] = useState<{ text: string; note: string } | null>(null);
  const [logic, setLogic] = useState<Logic | null>(null);
  const [confirmed, setConfirmed] = useState(false);
  const [task, setTask] = useState<ThinkingTask>(null);
  const [thinkingError, setThinkingError] = useState<string | null>(null);

  const [code, setCode] = useState(kept?.code ?? "");
  const [codeProblems, setProblems] = useState<CodeProblem[]>([]);
  const [result, setResult] = useState<Execution | null>(null);
  const [running, setRunning] = useState(false);
  const [codeError, setCodeError] = useState<string | null>(null);
  const [testInput, setTestInput] = useState<Input>(problem.example);
  const [focus, setFocus] = useState<Focus | null>(null);

  const [report, setReport] = useState<Report | null>(null);
  const [ideas, setIdeas] = useState<MistakeIdeas[]>([]);
  const [voice, setVoice] = useState<LanguageCode>(() => getChoices().hear);
  const [gain, setGain] = useState<Gain | null>(null);
  const [counted, setCounted] = useState(true); // the example is not the student's work
  const [showReport, setShowReport] = useState(false);
  const [demo, setDemo] = useState(false);
  const [saved, setSaved] = useState(false); // the example uses an earlier answer
  const [analysing, setAnalysing] = useState(false);
  const [analyseError, setAnalyseError] = useState<string | null>(null);
  const [playing, setPlaying] = useState(false);
  const [showProblem, setShowProblem] = useState(true);

  const open = useRef(true);
  useEffect(() => {
    open.current = true;
    return () => {
      open.current = false;
    };
  }, []);

  const analysis = useRef(0);
  const clearReport = () => {
    analysis.current++; // an answer about an older report is ignored
    setReport(null);
    setIdeas([]);
    setShowReport(false);
    setAnalyseError(null);
    setFocus(null);
  };
  const clearLogic = () => {
    setLogic(null);
    setSaved(false);
    setConfirmed(false);
    setThinkingError(null);
    clearReport();
  };

  const changeCode = useCallback((next: string) => {
    setCode(next);
    setProblems([]);
    setResult(null);
    setCodeError(null);
    clearReport();
  }, []);

  const read = async (text: string): Promise<Logic | null> => {
    setExplanation(text);
    clearLogic();
    setTask("reading");
    try {
      const found = await api.readLogic(problem.id, text);
      if (!open.current) return null;
      setLogic(found);
      return found;
    } catch (error) {
      setThinkingError(messageOf(error));
      return null;
    } finally {
      setTask(null);
    }
  };

  const hear = async (audio: Blob, language: string) => {
    clearLogic();
    setTask("transcribing");
    try {
      const { transcript, warnings, language_code } = await api.transcribe(audio, language);
      setExplanation(transcript);
      if (isLanguage(language_code)) setVoice(language_code); // reply in the language that was spoken
      setHeard({
        text: transcript,
        note: warnings.includes("language_mismatch")
          ? "This is not the language you chose, so check it carefully."
          : warnings.includes("check_carefully")
            ? "The speech was not very clear, so check it carefully."
            : "",
      });
    } catch (error) {
      setThinkingError(messageOf(error));
    } finally {
      setTask(null);
    }
  };

  const run = async (input: Input) => {
    setRunning(true);
    setCodeError(null);
    setResult(null);
    try {
      const done = await api.runCode(problem.id, code, input);
      setResult(done);
      setProblems(done.code_errors);
    } catch (error) {
      setCodeError(messageOf(error));
    } finally {
      setRunning(false);
    }
  };

  const replay = useCallback(
    (input: Input) => api.replay(problem.id, logic!, code, input),
    [problem.id, logic, code],
  );

  const speak = useCallback(
    (kind: Finding["kind"], language: LanguageCode) => {
      const idea = ideas.find((mistake) => mistake.kind === kind)?.suggestions[0]?.idea ?? null;
      return api.speak(problem.id, logic!, code, kind, language, idea);
    },
    [problem.id, logic, code, ideas],
  );

  const isExample = example !== undefined && (code === example.code || explanation === example.explanation);
  const own = !isExample && (explanation.trim() !== "" || hasCode(code));
  useEffect(() => {
    if (own && !playing) drafts.set(problem.id, { explanation, code });
  }, [own, playing, problem.id, explanation, code]);

  // Nothing is stored, so refreshing the page in the middle of the work asks first.
  const unfinished = own && !report;
  useEffect(() => {
    if (!unfinished) return;
    const ask = (event: BeforeUnloadEvent) => event.preventDefault();
    window.addEventListener("beforeunload", ask);
    return () => window.removeEventListener("beforeunload", ask);
  }, [unfinished]);

  const restore = () => {
    const draft = drafts.get(problem.id)!;
    changeCode(draft.code);
    clearLogic();
    setHeard(null);
    setExplanation(draft.explanation);
  };

  const analyse = async (meant: Logic, written: string, said: string, isDemo = false) => {
    clearReport();
    const mine = analysis.current;
    setDemo(isDemo);
    setAnalysing(true);
    try {
      const next = await api.analyse(problem.id, meant, written);
      if (!open.current) return;
      if (next.verdict === "code_cannot_run") {
        setResult(null);
        setProblems(next.code_errors);
        setAnalyseError(next.summary);
      } else if (next.verdict === "unclear_explanation") {
        setLogic({ ...meant, ambiguities: next.questions });
        setConfirmed(false);
        setAnalyseError(next.summary);
      } else {
        const mineToCount = said.trim() !== example?.explanation.trim();
        const attempt = attemptFrom(problem.id, meant, written, next);
        setCounted(mineToCount);
        setGain(mineToCount ? record(attempt, problems) : null);
        setReport(next);
        setShowReport(true);
        if (next.findings.length) {
          // The report is complete without this, so a failure stays silent.
          api.findIdeas(problem.id, meant, written, said).then(
            (found) => {
              if (mineToCount) addIdeas(attempt.id, found);
              if (mine === analysis.current) setIdeas(found);
            },
            () => {},
          );
        }
      }
    } catch (error) {
      setAnalyseError(messageOf(error));
    } finally {
      setAnalysing(false);
    }
  };

  /** The whole real flow for an example student, with pauses so it can be followed. */
  const playExample = async () => {
    if (!example) return;
    setPlaying(true);
    setShowReport(false);
    setHeard(null);
    changeCode(example.code);
    let found = await read(example.explanation);
    if (!found && open.current) {
      // Judges can still see the whole comparison when the Sarvam allowance is used up. It runs
      // now; only the reading of the explanation is from earlier, and the screen says so.
      found = example.savedLogic;
      setThinkingError(null);
      setLogic(found);
      setSaved(true);
    }
    if (found && !found.ambiguities.length && open.current) {
      await wait(1600);
      setConfirmed(true);
      await wait(700);
      if (open.current) await analyse(found, example.code, example.explanation, true);
    }
    setPlaying(false);
  };

  const started = useRef(false);
  useEffect(() => {
    if (startWithExample && !started.current) {
      started.current = true;
      void playExample();
    }
  });

  const locked = playing || analysing;
  const ready = logic !== null && confirmed && hasCode(code);
  const missing = [
    !confirmed && (logic ? "confirm your logic" : "explain your logic"),
    !hasCode(code) && "write your code",
  ].filter(Boolean);
  const stages = [
    { name: "Explain", done: logic !== null },
    { name: "Confirm", done: confirmed },
    { name: "Code", done: hasCode(code) },
    { name: "Analyse", done: report !== null },
  ];
  const status =
    analyseError ??
    (analysing
      ? "Running your logic and your code on hundreds of inputs…"
      : playing
        ? saved
          ? `Sarvam AI cannot answer now, so the logic is ${example?.writtenByHand ? "written by hand" : "its earlier answer"} for this example. The comparison runs now.`
          : "Playing an example student. Everything here is a real run."
        : missing.length
          ? `To continue, ${missing.join(" and ")}.`
          : "Ready. LogicLens will run what you meant and what you wrote.");

  return (
    <div className="flex h-full flex-col">
      <header className="flex min-h-14 shrink-0 flex-wrap items-center gap-x-3 gap-y-1 border-b border-line bg-panel px-3 py-2">
        <button className="btn btn-quiet" onClick={onLeave} aria-label="Leave the workspace">
          <ArrowLeft size={18} aria-hidden />
        </button>
        <Logo size={26} />
        <h1 className="min-w-0 flex-1 truncate text-[17px] font-semibold lg:flex-none">{problem.title}</h1>
        <div className="order-last basis-full pb-1 lg:order-none lg:mx-auto lg:basis-auto lg:pb-0">
          <Progress stages={stages} />
        </div>
        {!showReport && (
          <button
            className="btn btn-quiet hidden lg:inline-flex"
            aria-expanded={showProblem}
            onClick={() => setShowProblem((shown) => !shown)}
          >
            {showProblem ? (
              <PanelLeftClose size={17} aria-hidden />
            ) : (
              <PanelLeftOpen size={17} aria-hidden />
            )}
            Problem
          </button>
        )}
        {isExample && drafts.has(problem.id) && (
          <button className="btn btn-quiet" disabled={locked || task !== null} onClick={restore}>
            Back to my work
          </button>
        )}
        {example && (
          <button className="btn" disabled={locked || task !== null} onClick={() => void playExample()}>
            Try example
          </button>
        )}
      </header>

      {showReport && report && logic ? (
        <ReportView
          problem={problem}
          report={report}
          logic={logic}
          code={code}
          testInput={testInput}
          demo={demo}
          saved={saved}
          ideas={ideas}
          voice={voice}
          gain={gain}
          counted={counted}
          onVoice={(language) => {
            setVoice(language);
            setChoices({ hear: language });
          }}
          onSpeak={speak}
          onReplay={replay}
          onBack={() => {
            setDemo(false);
            setShowReport(false);
          }}
          onFixLogic={clearLogic}
          onFixCode={(place) => {
            setFocus(place && { ...place });
            setShowReport(false);
          }}
        />
      ) : (
        <>
          <main
            className={`grid min-h-0 flex-1 auto-rows-max gap-px overflow-y-auto bg-line lg:gap-3 lg:bg-ground lg:p-3 lg:auto-rows-auto lg:grid-rows-[minmax(0,1fr)] lg:overflow-hidden ${
              showProblem
                ? "lg:grid-cols-[17rem_minmax(0,1fr)_minmax(0,1.15fr)]"
                : "lg:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)]"
            }`}
          >
            <ProblemPanel problem={problem} hidden={!showProblem} />
            <ThinkingPanel
              steps={problem.steps}
              explanation={explanation}
              heard={heard}
              logic={logic}
              confirmed={confirmed}
              task={task}
              locked={locked}
              error={thinkingError}
              onExplanation={(text) => {
                setExplanation(text);
                setThinkingError(null);
              }}
              onAudio={(audio, language) => void hear(audio, language)}
              onError={setThinkingError}
              onRead={(text) => void read(text)}
              onConfirm={() => setConfirmed(true)}
              onEdit={clearLogic}
            />
            <CodePanel
              problem={problem}
              code={code}
              problems={codeProblems}
              focus={focus}
              result={result}
              running={running}
              locked={locked || running}
              error={codeError}
              input={testInput}
              onInput={setTestInput}
              onCode={changeCode}
              onRun={(input) => void run(input)}
            />
          </main>
          <footer className="flex min-h-[4.5rem] shrink-0 flex-wrap items-center justify-end gap-x-5 gap-y-2 border-t border-line bg-panel px-4 py-3">
            <p role="status" className={`flex-1 basis-60 ${analyseError ? "text-error" : "text-soft"}`}>
              {status}
            </p>
            {report && (
              <button className="btn" onClick={() => setShowReport(true)}>
                Open report
              </button>
            )}
            <button
              className="btn btn-main btn-large py-2.5"
              disabled={!ready || locked || running || task !== null}
              onClick={() => void analyse(logic!, code, explanation)}
            >
              {analysing ? (
                <LoaderCircle size={18} className="animate-spin" aria-hidden />
              ) : (
                <ScanSearch size={18} aria-hidden />
              )}
              Analyse logic
            </button>
          </footer>
        </>
      )}
    </div>
  );
}

function ProblemPanel({ problem, hidden }: { problem: Problem; hidden: boolean }) {
  return (
    <section
      aria-labelledby="problem-title"
      className={`bg-panel lg:min-h-0 lg:overflow-y-auto lg:bg-transparent ${hidden ? "lg:hidden" : ""}`}
    >
      <header className="flex h-12 items-center border-b-2 border-line px-4 lg:border-b-0 lg:px-2">
        <h2 id="problem-title" className="text-[16px] font-semibold">
          Problem
        </h2>
      </header>
      <div className="space-y-5 p-4 lg:px-2 lg:pt-1">
        <p className="text-[16px] leading-relaxed">{problem.statement}</p>
        <div>
          <h3 className="mb-1 text-soft">Examples</h3>
          <ul className="space-y-2.5">
            {[{ input: problem.example, output: problem.example_output, note: "" }, ...problem.more_examples].map(
              ({ input, output, note }) => (
                <li key={showInput(input)}>
                  <p className="font-mono text-[14px]">{showInput(input)}</p>
                  <p>
                    prints <span className="font-mono text-[14px]">{output}</span>
                  </p>
                  {note && <p className="text-[13px] text-soft">{note}</p>}
                </li>
              ),
            )}
          </ul>
        </div>
        <div>
          <h3 className="mb-1 text-soft">Rules</h3>
          <ul className="list-disc space-y-1 pl-4 marker:text-soft">
            {problem.constraints.map((rule) => (
              <li key={rule}>{rule}</li>
            ))}
          </ul>
        </div>
        <div>
          <h3 className="text-soft">Ready for your code</h3>
          <ul className="space-y-1">
            {namesOf(problem).map((name) => (
              <li key={name}>
                <code className="font-mono text-[14px]">{name}</code>, {problem.variables[name]}
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}
