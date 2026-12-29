export function setupPilotFeedback({ api, profileId, show, goHome }) {
  const $ = (id) => document.getElementById(id);
  const endpoint = `/profiles/${encodeURIComponent(profileId)}/bot/pilot-feedback`;
  const form = $("feedback-form"), status = $("feedback-status");
  const save = $("feedback-save"), remove = $("feedback-delete");
  const fields = { usefulness: $("feedback-usefulness"), reuse: $("feedback-reuse"),
    monthly_price: $("feedback-price"), main_barrier: $("feedback-barrier") };
  let request = 0, pending = false;

  function busy(value) {
    pending = value;
    for (const field of Object.values(fields)) field.disabled = value;
    save.disabled = remove.disabled = value;
  }

  function populate(feedback) {
    for (const [key, field] of Object.entries(fields)) field.value = feedback?.[key] ?? "";
    remove.hidden = !feedback;
  }

  async function open() {
    show("pilot-feedback");
    const mine = ++request;
    populate(null); busy(true); status.textContent = "Loading saved feedback…";
    try {
      const data = await api(endpoint, undefined, "GET");
      if (mine !== request) return;
      populate(data.feedback);
      status.textContent = data.feedback ? "Your saved feedback is shown." : "";
      busy(false);
    } catch (error) {
      if (mine !== request) return;
      status.textContent = error.message || "Feedback could not be loaded. Return home and try again.";
      // Keep the form disabled until the saved response can be loaded.
    }
  }

  $("feedback-open").addEventListener("click", open);
  $("feedback-back").addEventListener("click", () => { request++; goHome(); });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (pending) return;
    const body = Object.fromEntries(Object.entries(fields).map(([key, field]) => [key, field.value]));
    body.usefulness = Number(body.usefulness);
    const mine = ++request;
    busy(true); status.textContent = "Saving feedback…";
    try {
      const data = await api(endpoint, body, "PUT");
      if (mine !== request) return;
      populate(data.feedback); status.textContent = "Feedback saved. Thank you.";
    } catch (error) {
      if (mine === request) status.textContent = error.message || "Feedback could not be saved.";
    } finally { if (mine === request) busy(false); }
  });
  remove.addEventListener("click", async () => {
    if (pending) return;
    const mine = ++request;
    busy(true); status.textContent = "Removing feedback…";
    try {
      await api(endpoint, undefined, "DELETE");
      if (mine !== request) return;
      populate(null); status.textContent = "Saved feedback removed.";
    } catch (error) {
      if (mine === request) status.textContent = error.message || "Feedback could not be removed.";
    } finally { if (mine === request) busy(false); }
  });
}
