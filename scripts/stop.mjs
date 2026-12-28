import { clearState, matchesHealth, readState, isRunning } from "./launcher-state.mjs";
import { stopProcessTree } from "./process-control.mjs";

async function stop() {
  const state = await readState();
  if (!state) {
    console.log("TeachBack is not running from the launcher.");
    return;
  }
  if (!isRunning(state.pid)) {
    await clearState();
    console.log("Removed the stale launcher record. TeachBack was already stopped.");
    return;
  }
  if (!(await matchesHealth(state))) {
    throw new Error(
      "The recorded process could not be verified. Check .local/teachback.log before stopping it manually.",
    );
  }
  await stopProcessTree(state.pid);
  await clearState();
  console.log("TeachBack stopped.");
}

stop().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
