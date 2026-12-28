"use client";
import { useEffect, useRef, useState, useSyncExternalStore } from "react";

type Result = { isFinal: boolean; 0: { transcript: string } };
type Recognition = {
  continuous: boolean;
  interimResults: boolean;
  lang: string;
  onresult: ((event: { resultIndex: number; results: ArrayLike<Result> }) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
  abort: () => void;
};
type SpeechWindow = Window & {
  SpeechRecognition?: new () => Recognition;
  webkitSpeechRecognition?: new () => Recognition;
};
function subscribe() {
  return () => {};
}
function supportedSnapshot() {
  const browser = window as SpeechWindow;
  return Boolean(browser.SpeechRecognition || browser.webkitSpeechRecognition);
}

export function useSpeech(onFinal: (text: string) => void) {
  const recognition = useRef<Recognition | null>(null);
  const callback = useRef(onFinal);
  const supported = useSyncExternalStore(subscribe, supportedSnapshot, () => false);
  const [recording, setRecording] = useState(false);
  const [interim, setInterim] = useState("");
  const [error, setError] = useState("");
  useEffect(() => {
    callback.current = onFinal;
  }, [onFinal]);
  useEffect(() => () => recognition.current?.abort(), []);
  function start() {
    const browser = window as SpeechWindow;
    const Constructor = browser.SpeechRecognition || browser.webkitSpeechRecognition;
    if (!Constructor) {
      setError("Speech is unavailable in this browser. You can type instead.");
      return;
    }
    const instance = new Constructor();
    instance.continuous = true;
    instance.interimResults = true;
    instance.lang = document.documentElement.lang || "en";
    instance.onresult = (event) => {
      let temporary = "";
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const result = event.results[i];
        if (result.isFinal) callback.current(result[0].transcript);
        else temporary += result[0].transcript;
      }
      setInterim(temporary);
    };
    instance.onerror = (event) => {
      setError(
        event.error === "not-allowed"
          ? "Microphone permission was denied. You can type instead."
          : "Speech capture stopped. Please try again or type instead.",
      );
      setRecording(false);
    };
    instance.onend = () => {
      setRecording(false);
      setInterim("");
      recognition.current = null;
    };
    recognition.current = instance;
    setError("");
    try {
      instance.start();
      setRecording(true);
    } catch {
      recognition.current = null;
      setError("Could not start the microphone. You can type instead.");
    }
  }
  function stop() {
    recognition.current?.stop();
    setRecording(false);
  }
  return { supported, recording, interim, error, start, stop };
}
