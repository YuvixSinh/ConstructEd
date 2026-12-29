export function formatPilotPrice(pence, locale = "en-GB") {
  if (!Number.isSafeInteger(pence) || pence < 1) throw new Error("Invalid pilot price.");
  return new Intl.NumberFormat(locale, { style: "currency", currency: "GBP" }).format(pence / 100);
}

export function setupPilotCheckout({ api, profileId }) {
  const $ = (id) => document.getElementById(id);
  const banner = $("pilot-checkout-banner"), open = $("pilot-checkout-open");
  const dialog = $("pilot-checkout-dialog"), close = $("pilot-checkout-close");
  const retry = $("pilot-checkout-retry"), status = $("pilot-checkout-status");
  const content = $("pilot-checkout-content"), link = $("pilot-checkout-link");
  let pending = false;

  async function loadOffer() {
    if (pending) return;
    pending = true; close.disabled = retry.disabled = true;
    content.hidden = retry.hidden = true; link.removeAttribute("href");
    status.textContent = "Loading the current pilot offer…";
    try {
      const offer = await api(`/profiles/${encodeURIComponent(profileId)}/pilot-checkout/offer`, {});
      $("pilot-checkout-price").textContent = `${formatPilotPrice(offer.price_pence)} one-time payment`;
      $("pilot-checkout-description").textContent = offer.description;
      $("pilot-checkout-terms").href = offer.terms_url;
      const support = $("pilot-checkout-support");
      support.textContent = offer.support_email; support.href = `mailto:${offer.support_email}`;
      $("pilot-checkout-reference").textContent = offer.offer_id;
      link.href = offer.checkout_url;
      content.hidden = false; status.textContent = "";
    } catch (error) {
      status.textContent = error.message || "The pilot offer could not be loaded.";
      retry.hidden = false;
    } finally { pending = false; close.disabled = retry.disabled = false; }
  }

  open.addEventListener("click", () => { dialog.showModal(); loadOffer(); });
  retry.addEventListener("click", loadOffer);
  close.addEventListener("click", () => { if (!pending) dialog.close(); });
  dialog.addEventListener("cancel", (event) => { if (pending) event.preventDefault(); });
  dialog.addEventListener("close", () => open.focus());
  api("/pilot-checkout", undefined, "GET").then((data) => { banner.hidden = !data.enabled; })
    .catch(() => { banner.hidden = true; });
}
