"use client";
import Link from "next/link";
import { useSyncExternalStore } from "react";
import { sessionReferences } from "./client";

function subscribe(callback: () => void) {
  window.addEventListener("storage", callback);
  return () => window.removeEventListener("storage", callback);
}
export function ResumeLink() {
  const id = useSyncExternalStore(
    subscribe,
    () => sessionReferences()[0] || "",
    () => "",
  );
  return id ? (
    <Link className="hero-resume" href={`/learn/${id}`}>
      Resume session
    </Link>
  ) : null;
}
