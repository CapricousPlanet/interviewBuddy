/** Reads text aloud through the browser's speech synthesizer. */

// Questions and feedback are both spoken (specs/frontend.md). Playback is the
// browser's job, not the backend's — no audio crosses the API boundary
// (ADR-0001).

import { useCallback, useEffect, useRef, useState } from "react";
import { supportsSpeechSynthesis } from "./support";

export interface Speaker {
  speaking: boolean;
  speak(text: string): void;
  stop(): void;
}

export function useSpeaker(): Speaker {
  const [speaking, setSpeaking] = useState(false);
  const spokenRef = useRef(false);

  const stop = useCallback(() => {
    if (!supportsSpeechSynthesis()) return;
    window.speechSynthesis.cancel();
    setSpeaking(false);
  }, []);

  const speak = useCallback(
    (text: string) => {
      if (!supportsSpeechSynthesis() || !text.trim()) return;
      // A queued utterance would talk over the next one; always start clean.
      window.speechSynthesis.cancel();

      const utterance = new SpeechSynthesisUtterance(text);
      utterance.onend = () => setSpeaking(false);
      utterance.onerror = () => setSpeaking(false);
      spokenRef.current = true;
      setSpeaking(true);
      window.speechSynthesis.speak(utterance);
    },
    [],
  );

  // Navigating away must not leave a voice talking over the next screen.
  useEffect(
    () => () => {
      if (spokenRef.current && supportsSpeechSynthesis()) window.speechSynthesis.cancel();
    },
    [],
  );

  return { speaking, speak, stop };
}
