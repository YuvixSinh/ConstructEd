import { readFile, rm } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { join } from "node:path";

export const root = fileURLToPath(new URL("..", import.meta.url));
export const localDir = join(root, ".local");
export const stateFile = join(localDir, "instance.json");
export const logFile = join(localDir, "teachback.log");

export function parsePort(value) {
  if (value === undefined || value === "") return 3000;
  if (!/^\d+$/.test(value)) throw new Error("TEACHBACK_PORT must be a number from 1 to 65535.");
  const port = Number(value);
  if (!Number.isInteger(port) || port < 1 || port > 65535) {
    throw new Error("TEACHBACK_PORT must be a number from 1 to 65535.");
  }
  return port;
}

export function isInstanceState(value) {
  return (
    !!value &&
    Number.isSafeInteger(value.pid) &&
    value.pid > 0 &&
    Number.isInteger(value.port) &&
    value.port > 0 &&
    value.port <= 65535 &&
    typeof value.instanceId === "string" &&
    value.instanceId.length > 0
  );
}

export async function readState() {
  try {
    const state = JSON.parse(await readFile(stateFile, "utf8"));
    if (!isInstanceState(state)) throw new Error("Invalid launcher state");
    return state;
  } catch (error) {
    if (error.code === "ENOENT") return null;
    throw new Error(
      "Cannot read .local/instance.json. Inspect the running app before removing this file.",
      { cause: error },
    );
  }
}

export function isRunning(pid) {
  try {
    process.kill(pid, 0);
    return true;
  } catch (error) {
    return error.code === "EPERM";
  }
}

export async function matchesHealth(state) {
  try {
    const response = await fetch(`http://127.0.0.1:${state.port}/api/health`, {
      signal: AbortSignal.timeout(2500),
    });
    const data = await response.json();
    return response.ok && data.instanceId === state.instanceId;
  } catch {
    return false;
  }
}

export async function clearState() {
  await rm(stateFile, { force: true });
}

export const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
