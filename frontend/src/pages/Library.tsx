import { Check, Circle, CircleDot, Search } from "lucide-react";
import { useRef, useState } from "react";
import { showInput } from "../parseInput";
import { byDifficulty, type Progress } from "../progress";
import type { Problem } from "../types";

const STATUS = {
  solved: { name: "Solved", icon: Check, style: "text-expected" },
  tried: { name: "Tried, not solved yet", icon: CircleDot, style: "text-warning" },
  new: { name: "Not started", icon: Circle, style: "text-soft" },
};
type Status = keyof typeof STATUS;

const DIFFICULTY = {
  Easy: { bars: 1, style: "text-expected" },
  Medium: { bars: 2, style: "text-warning" },
  Hard: { bars: 3, style: "text-error" },
};
type Difficulty = Problem["difficulty"];

const NONE = { words: "", concept: "", difficulty: "" as Difficulty | "", status: "" as Status | "" };

interface Props {
  problems: Problem[] | null;
  error: string | null;
  onRetry: () => void;
  progress: Progress;
  /** On its own page, its title is the title of the page. */
  page: boolean;
}

export function Library({ problems, error, onRetry, progress, page }: Props) {
  const Title = page ? "h1" : "h2";
  return (
    <section
      aria-labelledby="library-title"
      className="mx-auto w-full max-w-[80rem] px-5 py-9 sm:px-10 lg:py-11 2xl:max-w-[88rem]"
    >
      <Title id="library-title" className={`${page ? "text-3xl" : "text-2xl"} font-semibold tracking-tight`}>
        {page ? "Problems" : "Choose a problem"}
      </Title>
      {error ? (
        <p className="mt-5 flex flex-wrap items-center gap-3 text-error">
          {error}
          <button className="btn" onClick={onRetry}>
            Try again
          </button>
        </p>
      ) : problems === null ? (
        <p className="mt-5 text-soft">Loading problems…</p>
      ) : (
        <Catalogue problems={problems} progress={progress} Heading={page ? "h2" : "h3"} Name={page ? "h3" : "h4"} />
      )}
    </section>
  );
}

function Catalogue({
  problems,
  progress,
  Heading,
  Name,
}: {
  problems: Problem[];
  progress: Progress;
  Heading: "h2" | "h3";
  Name: "h3" | "h4";
}) {
  const [filter, setFilter] = useState(NONE);
  const search = useRef<HTMLInputElement>(null);
  const change = (part: Partial<typeof NONE>) => setFilter((old) => ({ ...old, ...part }));

  const clear = () => {
    setFilter(NONE);
    search.current?.focus(); // the button that was pressed goes away
  };

  const tried = new Set(progress.attempts.map(({ problem }) => problem));
  const statusOf = ({ id }: Problem): Status => (progress.solved.has(id) ? "solved" : tried.has(id) ? "tried" : "new");

  const words = filter.words.toLowerCase().split(/\s+/).filter(Boolean);
  const matches = (problem: Problem) => {
    const { title, statement, concept, difficulty, topics } = problem;
    const text = [title, statement, concept, difficulty, ...topics].join(" ").toLowerCase();
    return (
      words.every((word) => text.includes(word)) &&
      (!filter.concept || concept === filter.concept) &&
      (!filter.difficulty || difficulty === filter.difficulty) &&
      (!filter.status || statusOf(problem) === filter.status)
    );
  };

  const concepts = [...new Set(problems.map(({ concept }) => concept))].map((name) => ({
    name,
    all: problems.filter(({ concept }) => concept === name).sort(byDifficulty),
  }));
  const found = concepts
    .map(({ name, all }) => ({ name, all, shown: all.filter(matches) }))
    .filter(({ shown }) => shown.length);
  const count = found.reduce((sum, { shown }) => sum + shown.length, 0);
  const filtered = words.length > 0 || Boolean(filter.concept || filter.difficulty || filter.status);
  const solvedOf = (group: Problem[]) => group.filter((problem) => statusOf(problem) === "solved").length;

  return (
    <>
      <p className="mt-2 text-soft">
        {solvedOf(problems)} of {problems.length} solved. A problem counts when your logic and your code both pass.
      </p>

      <ul aria-label="Concepts" className="mt-6 grid grid-cols-2 gap-3 xl:grid-cols-4">
        {concepts.map(({ name, all }) => {
          const chosen = filter.concept === name;
          return (
            <li key={name}>
              <button
                aria-pressed={chosen}
                onClick={() => change({ concept: chosen ? "" : name })}
                className={`flex h-full w-full flex-col justify-between gap-3 rounded-lg border p-3 text-left sm:p-4 transition-colors ${
                  chosen ? "border-thinking bg-thinking/10" : "border-line bg-panel hover:border-edge"
                }`}
              >
                <span className="flex flex-wrap items-baseline justify-between gap-x-3">
                  <span className="leading-snug font-semibold sm:text-[16px]">{name}</span>{" "}
                  <span className="shrink-0 text-[13px] text-soft tabular-nums">
                    {solvedOf(all)} of {all.length} solved
                  </span>
                </span>
                {/* One cell for each problem, like the arrays in the execution panels. */}
                <span aria-hidden className="flex gap-1.5">
                  {all.map((problem) => (
                    <Cell key={problem.id} status={statusOf(problem)} />
                  ))}
                </span>
              </button>
            </li>
          );
        })}
      </ul>

      <div role="search" aria-label="Problems" className="mt-6 grid gap-3 sm:grid-cols-[minmax(0,1fr)_auto_auto]">
        <label className="relative block">
          <span className="sr-only">Search problems</span>
          <Search size={17} aria-hidden className="absolute top-1/2 left-3 -translate-y-1/2 text-soft" />
          <input
            ref={search}
            type="search"
            className="field h-11 pl-9.5!"
            placeholder="Search by name or topic"
            value={filter.words}
            onChange={(event) => change({ words: event.target.value })}
          />
        </label>
        <Choice
          label="Difficulty"
          any="Any difficulty"
          value={filter.difficulty}
          options={Object.keys(DIFFICULTY).map((name) => [name, name])}
          onChange={(value) => change({ difficulty: value as Difficulty | "" })}
        />
        <Choice
          label="Status"
          any="Any status"
          value={filter.status}
          options={Object.entries(STATUS).map(([key, { name }]) => [key, name])}
          onChange={(value) => change({ status: value as Status | "" })}
        />
      </div>

      <div className="mt-3 flex min-h-10 flex-wrap items-center gap-x-3">
        <p role="status" className="text-soft">
          {filtered ? `Showing ${count} of ${problems.length} problems` : `${problems.length} problems`}
        </p>
        {filtered && (
          <button className="btn btn-quiet underline underline-offset-4" onClick={clear}>
            Clear filters
          </button>
        )}
      </div>

      {count === 0 ? (
        <p className="mt-2 rounded-lg border border-dashed border-line p-6 text-[16px]">
          No problem matches. Try another word, or clear the filters.
        </p>
      ) : (
        found.map(({ name, shown }) => (
          <section key={name} aria-label={name} className="mt-4 mb-8">
            <Heading className="text-xl font-semibold">{name}</Heading>
            <ul className="mt-3 divide-y divide-line overflow-hidden rounded-lg border border-line bg-panel">
              {shown.map((problem) => (
                <Row key={problem.id} problem={problem} status={statusOf(problem)} Name={Name} />
              ))}
            </ul>
          </section>
        ))
      )}
    </>
  );
}

function Cell({ status }: { status: Status }) {
  const { icon: Icon, style } = STATUS[status];
  const box = { solved: "border-expected bg-expected/20", tried: "border-warning", new: "border-line" }[status];
  return (
    <span className={`grid h-8 max-w-12 flex-1 place-items-center rounded-md border-2 ${box}`}>
      {status !== "new" && <Icon size={15} className={style} />}
    </span>
  );
}

function Choice({
  label,
  any,
  value,
  options,
  onChange,
}: {
  label: string;
  any: string;
  value: string;
  options: [string, string][];
  onChange: (value: string) => void;
}) {
  return (
    <select aria-label={label} className="field h-11 sm:w-auto" value={value} onChange={(event) => onChange(event.target.value)}>
      <option value="">{any}</option>
      {options.map(([key, name]) => (
        <option key={key} value={key}>
          {name}
        </option>
      ))}
    </select>
  );
}

function Row({ problem, status, Name }: { problem: Problem; status: Status; Name: "h3" | "h4" }) {
  const { name, icon: Icon, style } = STATUS[status];
  const { bars, style: tone } = DIFFICULTY[problem.difficulty];
  return (
    <li className="grid items-center gap-x-8 gap-y-3 p-4 sm:px-5 lg:grid-cols-[minmax(0,1fr)_17rem_7.5rem]">
      <div>
        <Name className="text-[17px] font-semibold tracking-tight">{problem.title}</Name>
        <p className="mt-0.5 max-w-[68ch] text-soft">{problem.statement}</p>
        <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-[13px]">
          <span className={`flex items-center gap-1.5 ${tone}`}>
            <span aria-hidden className="flex items-end gap-0.5">
              {[1, 2, 3].map((bar) => (
                <span
                  key={bar}
                  className={`w-1 rounded-sm ${bar <= bars ? "bg-current" : "bg-line"}`}
                  style={{ height: 4 + bar * 3 }}
                />
              ))}
            </span>
            <span className="sr-only">Difficulty: </span>
            {problem.difficulty}
          </span>
          <span className={`flex items-center gap-1.5 ${style}`}>
            <Icon size={14} aria-hidden />
            <span className="sr-only">Status: </span>
            {name}
          </span>
        </div>
      </div>
      <p className="font-mono text-[14px] break-words">
        {showInput(problem.example)} <span className="px-1 font-sans text-soft">prints</span> {problem.example_output}
      </p>
      <a
        href={`#/solve/${problem.id}`}
        className={`btn justify-self-start lg:justify-self-end ${status === "solved" ? "" : "btn-main"}`}
        aria-label={`Solve ${problem.title}${status === "solved" ? " again" : ""}`}
      >
        {status === "solved" ? "Solve again" : "Solve"}
      </a>
    </li>
  );
}
