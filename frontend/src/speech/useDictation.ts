/** Turns the microphone into appended transcript text. */

// Audio never leaves the browser: recognition runs here and only the resulting
// string is ever sent anywhere (ADR-0001). The hook owns no transcript state of
// its own — it appends to whatever the caller holds, so typing and speaking
// write to the same field.

import { useCallback, useEffect, useRef, useState } from "react";
import { speechRecognitionConstructor } from "./support";

export interface Dictation {
  listening: boolean;
  /** Words recognized but not yet finalized. Shown greyed, never submitted alone. */
  interim: string;
  error: string | null;
  start(): void;
  stop(): void;
}

const MESSAGES: Record<string, string> = {
  "not-allowed": "Microphone access was blocked. Allow it in the address bar, or type your answer.",
  "service-not-allowed": "This browser blocked speech recognition. Type your answer instead.",
  "audio-capture": "No microphone found. Plug one in, or type your answer.",
  network: "Speech recognition lost its connection. Try again, or type your answer.",
};

export function useDictation(onFinalText: (text: string) => void): Dictation {
  const [listening, setListening] = useState(false);
  const [interim, setInterim] = useState("");
  const [error, setError] = useState<string | null>(null);

  const recognitionRef = useRef<SpeechRecognition | null>(null);
  // Kept in a ref so restarting recognition never rebinds a stale callback.
  const onFinalRef = useRef(onFinalText);
  onFinalRef.current = onFinalText;

  const stop = useCallback(() => {
    recognitionRef.current?.stop();
    setListening(false);
    setInterim("");
  }, []);

  const start = useCallback(() => {
    const Recognition = speechRecognitionConstructor();
    if (!Recognition) {
      setError("This browser can't listen. Type your answer instead.");
      return;
    }

    setError(null);
    const recognition = new Recognition();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = "en-US";

    recognition.onresult = (event) => {
      let finalText = "";
      let pending = "";
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const result = event.results[i];
        if (!result) continue;
        const text = result[0]?.transcript ?? "";
        if (result.isFinal) finalText += text;
        else pending += text;
      }
      setInterim(pending);
      if (finalText.trim()) onFinalRef.current(finalText.trim());
    };

    recognition.onerror = (event) => {
      // "aborted" and "no-speech" are routine — a pause in speaking, or our own
      // stop() call. Neither is worth showing the user.
      if (event.error === "aborted" || event.error === "no-speech") return;
      setError(MESSAGES[event.error] ?? "Speech recognition stopped unexpectedly.");
      setListening(false);
    };

    recognition.onend = () => {
      setListening(false);
      setInterim("");
    };

    recognitionRef.current = recognition;
    recognition.start();
    setListening(true);
  }, []);

  // Leaving the screen mid-sentence must release the microphone.
  useEffect(() => () => recognitionRef.current?.abort(), []);

  return { listening, interim, error, start, stop };
}
