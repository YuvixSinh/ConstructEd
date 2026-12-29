const names = ["Nova", "Atlas", "Echo", "Orion", "Pixel", "Sage", "Milo", "Comet"];

export function validBotName(value) {
  const name = value.trim();
  return name.length > 0 && name.length <= 24 && /^[\p{L}\p{N}_ '\-]+$/u.test(name);
}

export function suggestedName(previous = "") {
  const choices = names.filter((name) => name !== previous);
  return choices[Math.floor(Math.random() * choices.length)];
}

export function setupWelcome({ create, retry }) {
  const $ = (id) => document.getElementById(id);
  const form = $("welcome-form"), name = $("welcome-name"), submit = $("create-bot");
  const status = $("welcome-status"), retryButton = $("welcome-retry");
  name.value = suggestedName();
  $("suggest-name").addEventListener("click", () => {
    name.value = suggestedName(name.value.trim());
    name.setCustomValidity("");
    name.focus();
  });
  name.addEventListener("input", () => name.setCustomValidity(""));
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (submit.disabled) return;
    const value = name.value.trim();
    if (!validBotName(value)) {
      name.setCustomValidity("Enter a name using the allowed characters.");
      name.reportValidity();
      return;
    }
    submit.disabled = true;
    status.textContent = "Creating your bot…";
    try { await create(value); }
    catch (error) {
      status.textContent = error.message || "Your bot could not be created. Please try again.";
      submit.disabled = false;
    }
  });
  retryButton.addEventListener("click", retry);
  return {
    ready() { submit.disabled = false; retryButton.hidden = true; status.textContent = ""; },
    failed() { submit.disabled = true; retryButton.hidden = false; status.textContent = "Could not connect to the app."; },
  };
}
