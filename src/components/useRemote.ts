"use client";
import { useCallback, useEffect, useState } from "react";
import { api, errorMessage } from "./client";

export function useRemote<T>(path: string, method = "GET") {
  const [result, setResult] = useState<{ key: string; data: T | null; error: string } | null>(null);
  const [attempt, setAttempt] = useState(0);
  const key = JSON.stringify([path, method, attempt]);
  const retry = useCallback(() => setAttempt((n) => n + 1), []);
  useEffect(() => {
    let active = true;
    api<T>(path, method, method === "POST" ? {} : undefined)
      .then((value) => {
        if (active) setResult({ key, data: value, error: "" });
      })
      .catch((e) => {
        if (active) setResult({ key, data: null, error: errorMessage(e) });
      });
    return () => {
      active = false;
    };
  }, [path, method, key]);
  return {
    data: result?.key === key ? result.data : null,
    error: result?.key === key ? result.error : "",
    retry,
  };
}
