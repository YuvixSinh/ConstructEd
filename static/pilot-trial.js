export function setupPilotTrial({ api, profileId }) {
  const banner = document.getElementById("pilot-trial-banner");
  const text = document.getElementById("pilot-trial-status");
  const minutes = document.getElementById("teaching-minutes");
  const submit = document.querySelector('#topic-form button[type="submit"]');
  let run = 0;
  async function refresh() {
    const mine = ++run;
    try {
      const trial = await api(`/profiles/${encodeURIComponent(profileId)}/pilot-trial`, undefined, "GET");
      if (mine !== run) return;
      banner.hidden = !trial.enabled;
      if (!trial.enabled) return;
      minutes.value = String(trial.minutes);
      for (const option of minutes.options) option.disabled = Number(option.value) !== trial.minutes;
      text.textContent = trial.remaining
        ? `${trial.remaining} of ${trial.sessions} free teaching sessions remaining · up to ${trial.minutes} minutes each.`
        : "You have used your three free sessions. Notes, reviews and learning checks remain available. Paid plans are not available yet.";
      if (trial.remaining === 0) {
        submit.disabled = true; submit.dataset.trialDisabled = "true";
      } else if (submit.dataset.trialDisabled) {
        submit.disabled = false; delete submit.dataset.trialDisabled;
      }
    } catch {
      // The server still checks the allowance when a lesson is started.
    }
  }
  refresh();
  return { refresh };
}
