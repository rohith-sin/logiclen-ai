import { useCallback, useEffect, useState } from "react";
import { ApiError, getProblems } from "./api";
import { Home, isPage } from "./Home";
import type { Problem } from "./types";
import { Workspace } from "./Workspace";

function useHash() {
  const [hash, setHash] = useState(window.location.hash);
  useEffect(() => {
    const update = () => setHash(window.location.hash);
    window.addEventListener("hashchange", update);
    return () => window.removeEventListener("hashchange", update);
  }, []);
  return hash.replace(/^#\/?/, "").split("/");
}

export function App() {
  const [page = "", id, mode] = useHash();
  const [problems, setProblems] = useState<Problem[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    setError(null);
    getProblems()
      .then(setProblems)
      .catch((reason) => setError(reason instanceof ApiError ? reason.message : "Try again."));
  }, []);
  useEffect(load, [load]);

  const problem = page === "solve" ? problems?.find((item) => item.id === id) : undefined;
  if (problem) {
    return (
      <Workspace
        key={problem.id}
        problem={problem}
        problems={problems!.length}
        startWithExample={mode === "example"}
        onLeave={() => (window.location.hash = "#/")}
      />
    );
  }
  if (page === "solve" && problems === null && !error) {
    return <p className="p-6 text-soft">Opening the workspace…</p>;
  }
  return <Home page={isPage(page) ? page : ""} problems={problems} error={error} onRetry={load} />;
}
