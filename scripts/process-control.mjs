import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { delay, isRunning } from "./launcher-state.mjs";

const run = promisify(execFile);

export async function stopProcessTree(pid) {
  if (!isRunning(pid)) return;
  if (process.platform === "win32") {
    await run("taskkill.exe", ["/PID", String(pid), "/T", "/F"], { windowsHide: true });
    return;
  }
  process.kill(-pid, "SIGTERM");
  for (let i = 0; i < 30 && isRunning(pid); i++) await delay(100);
  if (isRunning(pid)) process.kill(-pid, "SIGKILL");
}
