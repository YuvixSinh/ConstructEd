import type { Assessment, Report, Session } from "@/lib/contracts";

export class ClientError extends Error {
  constructor(
    message: string,
    public code?: string,
  ) {
    super(message);
  }
}

export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const response = await fetch(path, {
    method,
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
    cache: "no-store",
  });
  const data = await response.json();
  if (!response.ok)
    throw new ClientError(
      data.error?.message || "Something went wrong. Please try again.",
      data.error?.code,
    );
  return data as T;
}
export const getSession = async (id: string) =>
  (await api<{ session: Session }>(`/api/sessions/${encodeURIComponent(id)}`)).session;
export const getReport = async (id: string) =>
  (await api<{ report: Report }>(`/api/sessions/${encodeURIComponent(id)}/summary`, "POST", {}))
    .report;
export const getAssessment = async (id: string) =>
  (await api<{ assessment: Assessment }>(`/api/assessments/${encodeURIComponent(id)}`)).assessment;
const referencesKey = "teachback.sessions";
export function sessionReferences(): string[] {
  try {
    const value = JSON.parse(window.localStorage.getItem(referencesKey) || "[]");
    return Array.isArray(value) ? value.filter((id): id is string => typeof id === "string") : [];
  } catch {
    return [];
  }
}
export function rememberSession(id: string) {
  try {
    window.localStorage.setItem(
      referencesKey,
      JSON.stringify([id, ...sessionReferences().filter((ref) => ref !== id)]),
    );
  } catch {
    /* storage may be unavailable */
  }
}
export function forgetSession(id: string) {
  try {
    window.localStorage.setItem(
      referencesKey,
      JSON.stringify(sessionReferences().filter((ref) => ref !== id)),
    );
  } catch {
    /* storage may be unavailable */
  }
}
export function readDraft(id: string) {
  try {
    return window.localStorage.getItem(`teachback.draft.${id}`) || "";
  } catch {
    return "";
  }
}
export function saveDraft(id: string, draft: string) {
  try {
    if (draft) window.localStorage.setItem(`teachback.draft.${id}`, draft);
    else window.localStorage.removeItem(`teachback.draft.${id}`);
  } catch {
    /* storage may be unavailable */
  }
}
export function errorMessage(error: unknown) {
  return error instanceof Error ? error.message : "Something went wrong. Please try again.";
}
