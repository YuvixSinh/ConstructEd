import { spawn } from "node:child_process";
import { randomUUID } from "node:crypto";
import { closeSync, openSync } from "node:fs";
import { mkdir, writeFile } from "node:fs/promises";
import { createRequire } from "node:module";
import {
  clearState,
  delay,
  isRunning,
  localDir,
  logFile,
  matchesHealth,
  parsePort,
  readState,
  root,
  stateFile,
} from "./launcher-state.mjs";
import { stopProcessTree } from "./process-control.mjs";

const require = createRequire(import.meta.url);
const noOpen = process.argv.includes("--no-open");

function openBrowser(port) {
  if (noOpen) return;
  const url = `http://127.0.0.1:${port}`;
  const [command, args] =
    process.platform === "win32"
      ? ["cmd.exe", ["/d", "/c", "start", "", url]]
      : process.platform === "darwin"
        ? ["open", [url]]
        : ["xdg-open", [url]];
  const browser = spawn(command, args, { detached: true, stdio: "ignore", windowsHide: true });
  browser.on("error", () => console.log(`Open ${url} in your browser.`));
  browser.unref();
}

async function start() {
  const port = parsePort(process.env.TEACHBACK_PORT);
  const existing = await readState();
  if (existing) {
    if (await matchesHealth(existing)) {
      console.log(`TeachBack is already running at http://127.0.0.1:${existing.port}`);
      openBrowser(existing.port);
      return;
    }
    if (isRunning(existing.pid)) {
      throw new Error(
        "The recorded app process is still running but is not responding. Check .local/teachback.log.",
      );
    }
    await clearState();
  }

  const next = require.resolve("next/dist/bin/next");
  await mkdir(localDir, { recursive: true });
  const log = openSync(logFile, "a");
  const instanceId = randomUUID();
  const child = spawn(
    process.execPath,
    [next, "dev", "--webpack", "--hostname", "127.0.0.1", "--port", String(port)],
    {
      cwd: root,
      detached: true,
      windowsHide: true,
      stdio: ["ignore", log, log],
      env: { ...process.env, TEACHBACK_INSTANCE_ID: instanceId },
    },
  );
  closeSync(log);
  await new Promise((resolve, reject) => {
    child.once("spawn", resolve);
    child.once("error", reject);
  });
  const state = { pid: child.pid, port, instanceId };
  try {
    await writeFile(stateFile, JSON.stringify(state), { flag: "wx" });
  } catch (error) {
    await stopProcessTree(child.pid);
    throw error;
  }

  console.log("Starting TeachBack. The first compilation can take a minute.");
  for (let i = 0; i < 120; i++) {
    if (await matchesHealth(state)) {
      child.unref();
      console.log(`TeachBack is running at http://127.0.0.1:${port}`);
      console.log("Use Stop-TeachBack.cmd or npm run app:stop to stop it.");
      openBrowser(port);
      return;
    }
    if (!isRunning(child.pid)) break;
    await delay(500);
  }
  await stopProcessTree(child.pid);
  await clearState();
  throw new Error("TeachBack did not start. Check .local/teachback.log and the requested port.");
}

start().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
