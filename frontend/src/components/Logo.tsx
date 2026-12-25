/** One path in, three paths out: expected, intended and implemented logic. */
export function Logo({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" fill="none" strokeWidth="3" strokeLinecap="round" aria-hidden>
      <path d="M12 16C18 16 18 6 28 6" className="stroke-expected" />
      <path d="M12 16C18 16 18 26 28 26" className="stroke-code" />
      <path d="M3 16H28" className="stroke-thinking" />
      <circle cx="12" cy="16" r="3.6" className="fill-ground stroke-ink" strokeWidth="2.4" />
    </svg>
  );
}

export function Wordmark({ compact }: { compact?: boolean }) {
  return (
    <span className="flex items-center gap-2.5 text-[17px] font-semibold tracking-tight">
      <Logo /> <span className={compact ? "max-sm:sr-only" : ""}>LogicLens</span>
    </span>
  );
}
