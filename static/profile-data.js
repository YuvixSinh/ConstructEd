export function profileExportJson(data) {
  if (!data || data.format !== "constructed-profile-v1" || !data.profile_id) {
    throw new Error("The server returned an unrecognised profile export. Please try again.");
  }
  return JSON.stringify(data, null, 2) + "\n";
}

export async function deleteProfileData(api, profileId, forget) {
  const result = await api(`/profiles/${encodeURIComponent(profileId)}/data/delete`, { confirm: true });
  if (result?.ok !== true) throw new Error("Deletion was not confirmed. Please retry.");
  forget();
}

export function forgetBrowserProfile(profileId, local, session) {
  // Another tab may have created a new profile while this tab was open.
  try {
    const current = local.getItem("gotit-profile");
    if (current && current !== profileId) return;
    if (current === profileId) local.removeItem("gotit-profile");
  } catch { /* Storage is optional. */ }
  try { session.removeItem("gotit"); } catch { /* Storage is optional. */ }
}

export function setupProfileData({ api, profileId }) {
  const $ = (id) => document.getElementById(id);
  const dialog = $("profile-data-dialog"), opener = $("profile-data-open");
  const download = $("profile-data-export"), confirm = $("profile-data-confirm");
  const remove = $("profile-data-delete"), close = $("profile-data-close");
  const status = $("profile-data-status"), error = $("profile-data-error");
  let pending = false;

  function busy(value) {
    pending = value;
    dialog.setAttribute("aria-busy", String(value));
    download.disabled = close.disabled = confirm.disabled = value;
    remove.disabled = value || !confirm.checked;
  }

  opener.addEventListener("click", () => {
    confirm.checked = false;
    status.textContent = error.textContent = "";
    busy(false);
    dialog.showModal();
  });
  confirm.addEventListener("change", () => { remove.disabled = pending || !confirm.checked; });
  close.addEventListener("click", () => { if (!pending) dialog.close(); });
  dialog.addEventListener("cancel", (event) => { if (pending) event.preventDefault(); });
  dialog.addEventListener("close", () => opener.focus());

  download.addEventListener("click", async () => {
    if (pending) return;
    busy(true); error.textContent = ""; status.textContent = "Preparing your download…";
    try {
      const data = await api(`/profiles/${encodeURIComponent(profileId)}/data`, undefined, "GET");
      const blob = new Blob([profileExportJson(data)], { type: "application/json;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `get-it-profile-${new Date().toISOString().slice(0, 10)}.json`;
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      status.textContent = "Your profile download is ready.";
    } catch (failure) {
      status.textContent = "";
      error.textContent = failure.message || "Your profile could not be exported. Please try again.";
    } finally { busy(false); }
  });

  remove.addEventListener("click", async () => {
    if (pending || !confirm.checked) return;
    busy(true); error.textContent = ""; status.textContent = "Deleting your profile data…";
    try {
      await deleteProfileData(api, profileId, () => {
        // Access to storage itself can be unavailable in some browsers.
        let local, session;
        try { local = window.localStorage; } catch { /* Storage is optional. */ }
        try { session = window.sessionStorage; } catch { /* Storage is optional. */ }
        forgetBrowserProfile(profileId, local, session);
      });
      status.textContent = "Profile data deleted. Opening a fresh profile…";
      window.location.replace(window.location.pathname + window.location.search);
    } catch (failure) {
      status.textContent = "";
      error.textContent = `${failure.message || "Deletion could not be confirmed."} Your browser profile has been kept so you can retry deletion.`;
      busy(false);
    }
  });
}
