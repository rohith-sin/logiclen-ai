import { Component, type ReactNode } from "react";

/** The last resort: a mistake of ours must not leave an empty page. */
export class Failure extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <main className="mx-auto max-w-[34rem] px-5 py-24">
        <h1 className="text-3xl font-semibold tracking-tight">LogicLens stopped working</h1>
        <p className="mt-3 text-soft">This is a fault in LogicLens, not in your work. Your saved progress is safe.</p>
        <button
          className="btn btn-main btn-large mt-6"
          onClick={() => {
            window.location.hash = "#/";
            window.location.reload();
          }}
        >
          Open LogicLens again
        </button>
      </main>
    );
  }
}
