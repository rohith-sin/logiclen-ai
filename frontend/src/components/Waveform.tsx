import { useEffect, useRef } from "react";

const BARS = 72;

/** Shows the microphone's real level, newest on the right. */
export function Waveform({ analyser, onSound }: { analyser: AnalyserNode; onSound: () => void }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const report = useRef(onSound);
  report.current = onSound;

  useEffect(() => {
    const element = canvas.current!;
    const context = element.getContext("2d");
    if (!context) return;
    const ratio = window.devicePixelRatio || 1;
    element.width = element.clientWidth * ratio;
    element.height = element.clientHeight * ratio;
    context.fillStyle = getComputedStyle(element).color;

    const samples = new Uint8Array(analyser.fftSize);
    const levels: number[] = Array(BARS).fill(0);
    let frame = 0;
    let last = 0;
    const draw = (time: number) => {
      frame = requestAnimationFrame(draw);
      if (time - last < 45) return;
      last = time;
      analyser.getByteTimeDomainData(samples);
      const loudest = samples.reduce((top, value) => Math.max(top, Math.abs(value - 128)), 0);
      if (loudest >= 2) report.current();
      levels.push(Math.min(1, loudest / 70));
      levels.shift();
      const { width, height } = element;
      const gap = width / BARS;
      context.clearRect(0, 0, width, height);
      levels.forEach((level, index) => {
        const tall = Math.max(2 * ratio, level * height);
        context.fillRect(index * gap, (height - tall) / 2, gap * 0.55, tall);
      });
    };
    frame = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(frame);
  }, [analyser]);

  return <canvas ref={canvas} className="h-11 w-full min-w-0 text-thinking" aria-hidden />;
}
