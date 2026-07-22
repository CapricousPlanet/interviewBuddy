/** Reports whether this browser has the speech APIs the app requires. */

// Chrome only, per architecture.md §7. The test is feature detection rather
// than a user-agent sniff: what matters is whether the APIs are actually there.
// Anything missing them gets one explicit message instead of a broken mic
// button (specs/frontend.md, "Browser support").

export function speechRecognitionConstructor(): { new (): SpeechRecognition } | undefined {
  if (typeof window === "undefined") return undefined;
  return window.SpeechRecognition ?? window.webkitSpeechRecognition;
}

export function supportsSpeechRecognition(): boolean {
  return speechRecognitionConstructor() !== undefined;
}

export function supportsSpeechSynthesis(): boolean {
  return typeof window !== "undefined" && "speechSynthesis" in window;
}

export function isSupportedBrowser(): boolean {
  return supportsSpeechRecognition() && supportsSpeechSynthesis();
}
