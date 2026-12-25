import { BookOpen, BrainCircuit, Check, LayoutDashboard, List, Play, Settings as Cog, Trophy, type LucideIcon } from "lucide-react";
import { HeroDemo } from "./components/HeroDemo";
import { Wordmark } from "./components/Logo";
import { VERSIONS } from "./content";
import { Achievements } from "./pages/Achievements";
import { Dashboard } from "./pages/Dashboard";
import { MistakeMemory } from "./pages/MistakeMemory";
import { Settings } from "./pages/Settings";
import { showInput } from "./parseInput";
import type { Progress } from "./progress";
import { useProgress } from "./useProgress";
import type { Problem, Version } from "./types";

const PAGES = {
  "": { name: "Dashboard", icon: LayoutDashboard },
  problems: { name: "Problems", icon: List },
  mistakes: { name: "Mistake memory", icon: BrainCircuit },
  achievements: { name: "Achievements", icon: Trophy },
  how: { name: "How it works", icon: BookOpen },
  settings: { name: "Settings", icon: Cog },
} satisfies Record<string, { name: string; icon: LucideIcon }>;
export type HomePage = keyof typeof PAGES;
export const isPage = (page: string): page is HomePage => page in PAGES;

interface Props {
  page: HomePage;
  problems: Problem[] | null;
  error: string | null;
  onRetry: () => void;
}

const WIDTH = "mx-auto w-full max-w-[80rem] px-5 sm:px-10 2xl:max-w-[88rem]";

export function Home({ page, problems, error, onRetry }: Props) {
  const progress = useProgress(problems?.length ?? 0);
  return (
    <div className="flex h-full flex-col md:flex-row">
      <nav
        aria-label="Main"
        className="flex shrink-0 items-center gap-x-1 border-b border-line bg-panel p-2 md:w-60 md:flex-col md:items-stretch md:gap-1 md:border-r md:border-b-0 md:p-4"
      >
        <a href="#/" className="mr-auto rounded-md px-1 py-1 md:mr-0 md:mb-5" aria-label="LogicLens">
          <Wordmark compact />
        </a>
        {(Object.keys(PAGES) as HomePage[]).map((key) => {
          const { name, icon: Icon } = PAGES[key];
          return (
            <a
              key={key}
              href={`#/${key}`}
              title={name}
              aria-current={key === page ? "page" : undefined}
              className={`flex items-center gap-2.5 rounded-md p-2.5 transition-colors md:px-3 md:py-2 ${
                key === page ? "bg-raised text-ink" : "text-soft hover:text-ink"
              }`}
            >
              <Icon size={17} aria-hidden /> <span className="max-md:sr-only">{name}</span>
            </a>
          );
        })}
        <p className="mt-auto hidden px-3 text-[13px] text-soft md:block">
          You are a guest. There is nothing to sign up for, and your progress stays in this browser.
        </p>
      </nav>
      <main key={page} tabIndex={0} className="min-h-0 flex-1 overflow-y-auto focus-visible:-outline-offset-2">
        <Page page={page} progress={progress} problems={problems} error={error} onRetry={onRetry} />
      </main>
    </div>
  );
}

function Page({ page, progress, problems, error, onRetry }: Props & { progress: Progress }) {
  const library = <Library problems={problems} error={error} onRetry={onRetry} solved={progress.solved} />;
  if (page === "how") return <HowItWorks />;
  if (page === "problems") return library;
  if (page === "settings") return <Settings progress={progress} />;
  if (page === "achievements") return <Achievements progress={progress} />;
  if (page === "mistakes") return <MistakeMemory progress={progress} problems={problems ?? []} />;
  // Before the first attempt there is nothing to report, so newcomers see what LogicLens does.
  if (progress.attempts.length && problems) return <Dashboard progress={progress} problems={problems} />;
  return (
    <>
      <Hero />
      {library}
      <ThreeWays />
    </>
  );
}

function Hero() {
  return (
    <section className="relative border-b border-line">
      <div aria-hidden className="array-columns absolute inset-y-0 right-0 hidden w-[46%] lg:block" />
      <div
        className={`${WIDTH} relative grid grid-cols-[minmax(0,1fr)] items-center gap-x-14 gap-y-9 py-10 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] lg:py-14 2xl:py-20`}
      >
        <div>
          <h1 className="text-[2.5rem] leading-[1.06] font-bold tracking-[-0.03em] text-balance sm:text-[3.4rem] lg:text-[2.9rem] xl:text-[3.6rem]">
            Is the bug in your code, or in your thinking?
          </h1>
          <p className="mt-5 max-w-[46ch] text-[18px] leading-relaxed text-soft">
            Explain your algorithm out loud in Telugu, Tamil, Hindi, English or seven more Indian
            languages. Then write it in C.
            LogicLens runs both and shows you the exact step where they part.
          </p>
          <div className="mt-7 flex flex-wrap items-center gap-x-4 gap-y-3">
            <a href="#/solve/largest-element/example" className="btn btn-main btn-large">
              <Play size={17} fill="currentColor" aria-hidden /> Try example
            </a>
            <span className="text-soft">A real run, with no sign-up</span>
          </div>
        </div>
        <HeroDemo />
      </div>
    </section>
  );
}

function Library({ problems, error, onRetry, solved }: Omit<Props, "page"> & { solved: Set<string> }) {
  return (
    <section aria-labelledby="library-title" className={`${WIDTH} py-10 lg:py-12`}>
      <h2 id="library-title" className="mb-5 text-2xl font-semibold tracking-tight">
        Choose a problem
      </h2>
      {error ? (
        <p className="flex flex-wrap items-center gap-3 text-error">
          {error}
          <button className="btn" onClick={onRetry}>
            Try again
          </button>
        </p>
      ) : problems === null ? (
        <p className="text-soft">Loading problems…</p>
      ) : (
        <div className="space-y-4">
          {problems.map((problem) => (
            <ProblemCard key={problem.id} problem={problem} solved={solved.has(problem.id)} />
          ))}
        </div>
      )}
    </section>
  );
}

const DIFFICULTY = {
  Easy: "border-expected/60 text-expected",
  Medium: "border-warning/60 text-warning",
  Hard: "border-error/60 text-error",
};

function ProblemCard({ problem, solved }: { problem: Problem; solved: boolean }) {
  return (
    <article className="grid items-center gap-x-10 gap-y-5 rounded-lg border border-line bg-panel p-5 transition-colors hover:border-edge sm:p-6 lg:grid-cols-[minmax(0,1fr)_auto_auto]">
      <div>
        <ul aria-label="Difficulty and topics" className="mb-2.5 flex flex-wrap gap-2 text-[13px]">
          <li className={`rounded border px-2 py-0.5 ${DIFFICULTY[problem.difficulty]}`}>
            {problem.difficulty}
          </li>
          {problem.topics.map((topic) => (
            <li key={topic} className="rounded border border-transparent bg-raised px-2 py-0.5">
              {topic}
            </li>
          ))}
          {solved && (
            <li className="flex items-center gap-1 px-1 py-0.5 text-expected">
              <Check size={14} aria-hidden /> Solved
            </li>
          )}
        </ul>
        <h3 className="text-xl font-semibold tracking-tight">{problem.title}</h3>
        <p className="mt-1 max-w-[60ch] text-soft">{problem.statement}</p>
      </div>
      <p className="font-mono text-[15px]">
        {showInput(problem.example)} <span className="px-1.5 font-sans text-soft">prints</span>{" "}
        {problem.example_output}
      </p>
      <a
        href={`#/solve/${problem.id}`}
        className="btn btn-main"
        aria-label={`Solve ${problem.title}`}
      >
        Solve
      </a>
    </article>
  );
}

const WAYS: { version: Version; text: string; sample: string; mono: boolean }[] = [
  {
    version: "expected",
    text: "A solution we have checked. You see how it behaves only after you finish your own.",
    sample: "Hidden until you finish",
    mono: false,
  },
  {
    version: "intended",
    text: "What you said, written as steps you confirm. Mistakes are kept, and gaps become questions.",
    sample: "“index 1 nundi n-1 varaku velli”",
    mono: false,
  },
  {
    version: "code",
    text: "What your C really does when it runs, one step at a time.",
    sample: "for (int i = 1; i < n-1; i++)",
    mono: true,
  },
];

const ANSWERS = [
  { sign: "Your thinking differs from the expected logic", means: "The idea needs work." },
  { sign: "Your code differs from your thinking", means: "The idea may be fine. The code needs work." },
  { sign: "Both differ", means: "You see each mistake on its own." },
];

function ThreeWays() {
  return (
    <section className="border-t border-line bg-panel">
      <div className={`${WIDTH} py-10 lg:py-14`}>
        <h2 className="text-2xl font-semibold tracking-tight">One problem, three versions compared</h2>
        <p className="mt-2 max-w-[68ch] text-soft">
          A failed test only says that an answer is wrong. LogicLens runs three versions on the same
          inputs, so it can also say where the mistake began.
        </p>
        <div className="mt-7 grid gap-x-8 gap-y-7 md:grid-cols-3">
          {WAYS.map(({ version, text, sample, mono }) => (
            <div key={version} className={`border-t-4 pt-4 ${VERSIONS[version].rule}`}>
              <h3 className={`text-[17px] font-semibold ${VERSIONS[version].text}`}>
                {VERSIONS[version].name}
              </h3>
              <p className="mt-1.5 max-w-[46ch] md:min-h-[4.5rem] lg:min-h-[3.4rem]">{text}</p>
              <p className={`mt-3 text-soft ${mono ? "font-mono text-[14px]" : ""}`}>{sample}</p>
            </div>
          ))}
        </div>
        <dl className="mt-9 divide-y divide-line border-y border-line">
          {ANSWERS.map(({ sign, means }) => (
            <div key={sign} className="grid gap-x-8 py-3 md:grid-cols-2">
              <dt className="font-medium">{sign}</dt>
              <dd className="text-soft">{means}</dd>
            </div>
          ))}
        </dl>
      </div>
    </section>
  );
}

function HowItWorks() {
  return (
    <article className={`${WIDTH} py-10`}>
      <h1 className="text-3xl font-semibold tracking-tight">How LogicLens finds a mistake</h1>
      <ol className="mt-6 max-w-[68ch] list-decimal space-y-3 pl-5 text-[17px] marker:text-soft">
        <li>You explain your algorithm by voice or text, in any mix of languages.</li>
        <li>Sarvam AI writes it down as short steps. You check them, and nothing is corrected.</li>
        <li>You write the same algorithm in C.</li>
        <li>
          LogicLens runs a checked solution, your steps and your code on hundreds of inputs, and
          looks for the first point where they differ.
        </li>
        <li>You get the simplest input that shows the mistake, and the line or step behind it.</li>
      </ol>
      <h2 className="mt-10 text-xl font-semibold">What happens to your voice and work</h2>
      <p className="mt-2 max-w-[68ch]">
        Your recording and explanation are sent to Sarvam AI to be written down and read. LogicLens
        does not store them. Your code is run by LogicLens itself, and the verdict comes from that
        run, not from an AI guess. Your progress is a list of results in this browser, and you can
        clear it at any time.
      </p>
    </article>
  );
}
