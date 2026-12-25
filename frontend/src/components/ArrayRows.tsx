export interface Row {
  label: string;
  values: (number | string)[];
  /** Positions that differ from what was expected. */
  wrong?: number[];
  /** Positions to point out. */
  marked?: number[];
}

/** Arrays under each other, with the positions that matter picked out. */
export function ArrayRows({ rows }: { rows: Row[] }) {
  return (
    <dl className="slim space-y-3 overflow-x-auto pb-1">
      {rows.map(({ label, values, wrong = [], marked = [] }) => (
        <div key={label} className="sm:grid sm:grid-cols-[7.5rem_auto] sm:items-start sm:gap-3">
          <dt className="mb-1 text-soft sm:mb-0 sm:pt-2">{label}</dt>
          <dd className="flex gap-1.5">
            {values.length === 0 && <span className="pt-2 text-soft">nothing</span>}
            {values.map((value, index) => (
              <span key={index} className="w-12 shrink-0 text-center font-mono">
                <span
                  className={`block rounded-md border-2 py-1.5 text-[16px] leading-6 ${
                    wrong.includes(index)
                      ? "border-error bg-error/15"
                      : marked.includes(index)
                        ? "border-expected bg-expected/15"
                        : "border-transparent bg-raised"
                  }`}
                >
                  {value}
                </span>
                <span className="text-[11px] text-soft">{index}</span>
              </span>
            ))}
          </dd>
        </div>
      ))}
    </dl>
  );
}
