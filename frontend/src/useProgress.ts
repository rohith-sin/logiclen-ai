import { useMemo, useSyncExternalStore } from "react";
import { getAttempts, progressOf, subscribe } from "./progress";

export function useProgress(problems: number) {
  const attempts = useSyncExternalStore(subscribe, getAttempts);
  return useMemo(() => progressOf(attempts, problems), [attempts, problems]);
}
