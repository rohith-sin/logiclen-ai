import { useCallback, useEffect, useRef, useState } from "react";

export const MAX_SECONDS = 28;
const TYPES = ["audio/webm;codecs=opus", "audio/mp4", "audio/ogg;codecs=opus"];

/** Records from the microphone. The audio stays in memory. */
export function useRecorder(onAudio: (audio: Blob) => void, onError: (message: string) => void) {
  const [seconds, setSeconds] = useState(0);
  const [analyser, setAnalyser] = useState<AnalyserNode | null>(null);
  const [recording, setRecording] = useState(false);
  const recorder = useRef<MediaRecorder | null>(null);
  const wanted = useRef(true);
  const starting = useRef(false);

  const stop = useCallback(() => {
    if (recorder.current?.state === "recording") recorder.current.stop();
  }, []);

  const start = async () => {
    if (starting.current || recording) return;
    if (!navigator.mediaDevices || !window.MediaRecorder) {
      onError("This browser cannot record here. You can type your explanation instead.");
      return;
    }
    starting.current = true;
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (error) {
      const missing = error instanceof DOMException && error.name === "NotFoundError";
      onError(
        missing
          ? "No microphone was found. Connect one, or type your explanation."
          : "The microphone is blocked. Allow it in your browser, or type your explanation.",
      );
      return;
    } finally {
      starting.current = false;
    }
    if (!wanted.current) {
      stream.getTracks().forEach((track) => track.stop());
      return;
    }
    const type = TYPES.find((candidate) => MediaRecorder.isTypeSupported(candidate));
    const media = new MediaRecorder(stream, type ? { mimeType: type } : undefined);
    const chunks: Blob[] = [];
    const context = new AudioContext();
    const node = context.createAnalyser();
    node.fftSize = 512;
    context.createMediaStreamSource(stream).connect(node);

    const began = Date.now();
    const timer = window.setInterval(() => {
      const passed = Math.floor((Date.now() - began) / 1000);
      setSeconds(passed);
      if (passed >= MAX_SECONDS) stop();
    }, 200);

    media.ondataavailable = (event) => chunks.push(event.data);
    media.onstop = () => {
      window.clearInterval(timer);
      stream.getTracks().forEach((track) => track.stop());
      void context.close();
      setRecording(false);
      setAnalyser(null);
      if (wanted.current) onAudio(new Blob(chunks, { type: media.mimeType }));
    };
    recorder.current = media;
    setSeconds(0);
    setAnalyser(node);
    setRecording(true);
    media.start();
  };

  // Leaving the page stops the microphone and drops the recording.
  useEffect(() => {
    wanted.current = true;
    return () => {
      wanted.current = false;
      stop();
    };
  }, [stop]);

  return { recording, seconds, analyser, start, stop };
}
