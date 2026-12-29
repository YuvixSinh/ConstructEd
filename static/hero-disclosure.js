// Keep the visualisation available on phones without delaying access to lesson setup.
export function setupHeroDisclosure() {
  const disclosure = document.querySelector(".hero-brain-disclosure");
  if (!disclosure) return;
  const mobile = window.matchMedia("(max-width: 600px)");
  const sync = () => { disclosure.open = !mobile.matches; };
  sync();
  mobile.addEventListener("change", sync);
}
