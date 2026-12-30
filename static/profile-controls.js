const $ = (id) => document.getElementById(id);
const validName = /^[\p{L}\p{N}_ '\-]+$/u;

export function setupProfileControls({
  api, botProfilePath, applyBotProfile, invalidateProfile, getName, canEdit, afterReset, afterRename,
}) {
  let pending = false;
  const reset = $("reset-memory-dialog"), rename = $("rename-bot-dialog");
  const status = $("profile-status"), name = $("rename-bot-name");

  function setPending(dialog, value) {
    pending = value;
    dialog.querySelectorAll("button, input").forEach((control) => { control.disabled = value; });
    dialog.setAttribute("aria-busy", String(value));
  }

  for (const [dialog, opener, cancel, error] of [
    [reset, $("settings-reset"), $("reset-memory-cancel"), $("reset-memory-error")],
    [rename, $("settings-rename"), $("rename-bot-cancel"), $("rename-bot-error")],
  ]) {
    opener.addEventListener("click", () => {
      if (pending) return;
      if (!canEdit()) { status.textContent = "Please wait for the current lesson action to finish."; return; }
      error.textContent = "";
      status.textContent = "";
      if (dialog === rename) {
        name.value = getName() || "";
        name.setCustomValidity("");
      }
      dialog.showModal();
      if (dialog === rename) { name.focus(); name.select(); }
    });
    cancel.addEventListener("click", () => { if (!pending) dialog.close(); });
    dialog.addEventListener("cancel", (event) => { if (pending) event.preventDefault(); });
    dialog.addEventListener("close", () => {
      const menu = opener.closest(".bot-menu");
      if (menu) { menu.open = false; menu.querySelector("summary").focus(); }
      else opener.focus();
    });
  }

  $("reset-memory-confirm").addEventListener("click", async () => {
    if (pending) return;
    const error = $("reset-memory-error");
    error.textContent = "";
    setPending(reset, true);
    invalidateProfile();
    try {
      const data = await api(`${botProfilePath()}/reset`, {});
      applyBotProfile(data);
      reset.close();
      status.textContent = "Topic memory reset. Your lesson history is still available.";
      afterReset();
    } catch (e) { error.textContent = e.message || "Memory could not be reset. Please try again."; }
    finally { setPending(reset, false); }
  });

  name.addEventListener("input", () => name.setCustomValidity(""));
  $("rename-bot-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    if (pending) return;
    const value = name.value.trim();
    if (!value || !validName.test(value)) {
      name.setCustomValidity("Use letters, numbers, spaces, apostrophes, hyphens or underscores.");
      name.reportValidity();
      return;
    }
    const error = $("rename-bot-error");
    error.textContent = "";
    setPending(rename, true);
    invalidateProfile();
    try {
      const data = await api(botProfilePath(), { bot_name: value });
      applyBotProfile(data);
      rename.close();
      status.textContent = `Your bot is now called ${data.bot_name}.`;
      afterRename();
    } catch (e) { error.textContent = e.message || "Name could not be saved. Please try again."; }
    finally { setPending(rename, false); }
  });
}
