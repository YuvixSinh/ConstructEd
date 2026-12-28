// Pip's face: one original drawing whose parts change with its mood.
const SVG = `
<svg viewBox="0 0 120 120" role="img" aria-label="">
  <path class="sprout" d="M60 26C58 14 66 7 76 9C77 19 70 25 60 26Z"/>
  <path class="stem" d="M60 32V24"/>
  <rect class="head" x="16" y="30" width="88" height="76" rx="34"/>
  <g class="cheeks"><ellipse cx="34" cy="76" rx="7" ry="4.5"/><ellipse cx="86" cy="76" rx="7" ry="4.5"/></g>
  <g class="m curious">
    <circle class="eye" cx="45" cy="63" r="6.5"/><circle class="eye" cx="75" cy="63" r="6.5"/>
    <circle class="shine" cx="47.5" cy="60.5" r="2"/><circle class="shine" cx="77.5" cy="60.5" r="2"/>
    <path class="line" d="M67 48Q75 43 83 48"/><path class="line" d="M52 82Q60 87 68 82"/>
  </g>
  <g class="m confused">
    <circle class="eye" cx="45" cy="65" r="5"/><circle class="eye" cx="75" cy="63" r="7.5"/>
    <circle class="shine" cx="77.5" cy="60" r="2.2"/>
    <path class="line" d="M37 55L52 52"/><path class="line" d="M67 47Q76 41 84 49"/>
    <path class="line" d="M50 85Q55 80 60 84T70 83"/>
  </g>
  <g class="m gotit">
    <path class="line" d="M37 64Q45 53 53 64"/><path class="line" d="M67 64Q75 53 83 64"/>
    <path class="smile" d="M46 77Q60 82 74 77Q72 94 60 94Q48 94 46 77Z"/>
  </g>
</svg>`;
const MOODS = { curious: "curious", confused: "confused", gotit: "delighted" };

export function setFace(el, mood, name = "Bot") {
  if (!el.firstElementChild) el.innerHTML = SVG;
  el.dataset.face = mood;
  el.querySelector("svg").setAttribute("aria-label", `${name} looks ${MOODS[mood]}`);
  el.classList.remove("pop");
  void el.offsetWidth; // restart the animation
  el.classList.add("pop");
}
document.querySelectorAll(".face").forEach((el) => setFace(el, el.dataset.face));
