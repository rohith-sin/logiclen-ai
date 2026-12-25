import * as monaco from "monaco-editor/editor/editor.api";
import EditorWorker from "monaco-editor/editor/editor.worker?worker";
import "monaco-editor/languages/definitions/cpp/register";
import "monaco-editor/features/bracketMatching/register";
import "monaco-editor/features/comment/register";
import "monaco-editor/features/clipboard/register";
import "monaco-editor/features/find/register";
import "monaco-editor/features/hover/register";
import "monaco-editor/features/indentation/register";
import "monaco-editor/features/linesOperations/register";
import "monaco-editor/features/toggleTabFocusMode/register";
import "monaco-editor/features/wordOperations/register";
import { useEffect, useRef } from "react";
import { findSpan } from "../highlight";
import type { CodeProblem } from "../types";

/** A place to point out, such as where the report found the mistake. */
export interface Focus {
  line: number;
  expression: string | null;
}

self.MonacoEnvironment = { getWorker: () => new EditorWorker() };

monaco.editor.defineTheme("logiclens", {
  base: "vs-dark",
  inherit: true,
  rules: [
    { token: "keyword", foreground: "c9b8ff" },
    { token: "number", foreground: "f3d08a" },
    { token: "string", foreground: "9fe3c1" },
    { token: "comment", foreground: "8b90a0" },
  ],
  colors: {
    "editor.background": "#1e2028",
    "editor.lineHighlightBackground": "#24262f",
    "editorLineNumber.foreground": "#717686",
    "editorLineNumber.activeForeground": "#eceef4",
    "editorCursor.foreground": "#3fd0e6",
    "editor.selectionBackground": "#2d5560",
  },
});

export interface CodeEditorProps {
  value: string;
  onChange: (value: string) => void;
  problems: CodeProblem[];
  focus: Focus | null;
  readOnly: boolean;
}

export default function CodeEditor({ value, onChange, problems, focus, readOnly }: CodeEditorProps) {
  const host = useRef<HTMLDivElement>(null);
  const editor = useRef<monaco.editor.IStandaloneCodeEditor | null>(null);
  const change = useRef(onChange);
  change.current = onChange;

  useEffect(() => {
    const created = monaco.editor.create(host.current!, {
      value,
      language: "cpp",
      theme: "logiclens",
      ariaLabel: "Your C code. Press Control M to use Tab to leave the editor.",
      automaticLayout: true,
      fontFamily: '"JetBrains Mono Variable", Consolas, monospace',
      fontSize: 14,
      lineHeight: 22,
      minimap: { enabled: false },
      scrollBeyondLastLine: false,
      overviewRulerLanes: 0,
      padding: { top: 12, bottom: 12 },
      tabSize: 4,
      quickSuggestions: false,
      suggestOnTriggerCharacters: false,
      wordBasedSuggestions: "off",
    });
    editor.current = created;
    const listener = created.onDidChangeModelContent(() => change.current(created.getValue()));
    void document.fonts?.ready.then(() => monaco.editor.remeasureFonts());
    return () => {
      listener.dispose();
      created.getModel()?.dispose();
      created.dispose();
    };
    // The editor keeps its own text after it is created.
  }, []);

  useEffect(() => {
    if (editor.current && editor.current.getValue() !== value) editor.current.setValue(value);
  }, [value]);

  useEffect(() => editor.current?.updateOptions({ readOnly }), [readOnly]);

  useEffect(() => {
    const model = editor.current?.getModel();
    if (!model) return;
    monaco.editor.setModelMarkers(
      model,
      "logiclens",
      problems
        .filter((problem) => problem.line)
        .map((problem) => {
          const line = Math.min(problem.line!, model.getLineCount());
          return {
            severity: monaco.MarkerSeverity.Error,
            message: problem.message,
            startLineNumber: line,
            endLineNumber: line,
            startColumn: model.getLineFirstNonWhitespaceColumn(line) || 1,
            endColumn: model.getLineMaxColumn(line),
          };
        }),
    );
  }, [problems, value]);

  useEffect(() => {
    const model = editor.current?.getModel();
    if (!focus || !model || focus.line > model.getLineCount()) return;
    const { line, expression } = focus;
    const span = findSpan(model.getLineContent(line), expression);
    const marks = editor.current!.createDecorationsCollection([
      {
        range: new monaco.Range(line, 1, line, 1),
        options: { isWholeLine: true, className: "mistake-line" },
      },
      ...(span
        ? [
            {
              range: new monaco.Range(line, span[0] + 1, line, span[1] + 1),
              options: { inlineClassName: "mistake-text" },
            },
          ]
        : []),
    ]);
    editor.current!.revealLineInCenterIfOutsideViewport(line);
    editor.current!.setPosition({ lineNumber: line, column: span ? span[1] + 1 : 1 });
    editor.current!.focus();
    return () => marks.clear();
  }, [focus]);

  return <div ref={host} className="h-full w-full" />;
}
