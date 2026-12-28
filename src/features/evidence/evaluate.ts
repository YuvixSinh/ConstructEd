import type { Evidence } from "@/lib/contracts";
import { photosynthesis } from "@/data/photosynthesis";
const terms: Record<string, RegExp> = {
  C01: /photosynthes/i,
  C02: /chloroplast/i,
  C03: /chlorophyll/i,
  C04: /light|sunlight|sunshine/i,
  C05: /\bwater\b/i,
  C06: /carbon dioxide|\bCO2\b/i,
  C07: /sugar|glucose|food/i,
  C08: /oxygen|\bO2\b/i,
  C09: /\bmatter\b|material|carbon|mass/i,
  C10: /respir(?:ation|e|es|ing)/i,
  C11: /chemical energy/i,
};
const links: Record<string, RegExp[]> = {
  E01: [
    /light|sunlight|sunshine/i,
    /energ(?:y|ies)|power/i,
    /photosynthes|sugar|glucose|make|food/i,
  ],
  E02: [/chlorophyll/i, /absorbs?|captures?|takes? in/i, /light|sunlight/i],
  E03: [/photosynthes/i, /chloroplast/i, /in|occurs?|happens?|takes? place/i],
  E04: [
    /carbon dioxide|\bCO2\b/i,
    /\bcarbon\b/i,
    /sugar|glucose|plant (?:mass|material)|biomass/i,
    /suppl|comes? from|source|provid|contribut|from carbon/i,
  ],
  E05: [/water/i, /oxygen/i, /from|suppl|comes?|release|split/i],
  E06: [/water/i, /matter|material|input|reactant|used|uses|needed|requires/i],
  E07: [
    /photosynthes|plants?|it\b/i,
    /makes?|produces?|creates?|forms?|builds?|made/i,
    /sugar|glucose/i,
  ],
  E08: [/photosynthes|plants?|it\b/i, /releases?|produces?|gives? off|output/i, /oxygen/i],
  E09: [/sugar|glucose/i, /stores?|stored|contain|holds?/i, /chemical energy|energy/i],
  E10: [/respir/i, /sugar|glucose/i, /uses?|breaks? down|consumes?/i],
  E11: [/photosynthes/i, /respir/i, /while|whereas|but|different|instead|unlike/i],
  E12: [/light|sunlight/i, /matter|material/i, /not|doesn.t|isn.t|different|rather|while|whereas/i],
};
export function evaluateTurn(text: string, turnId: string): Evidence[] {
  const result: Evidence[] = [];
  const add = (elementId: string, state: Evidence["state"], excerpt: string) => {
    const index = result.findIndex((e) => e.elementId === elementId);
    const item = { id: turnId + ":" + elementId, elementId, state, turnId, excerpt };
    if (index < 0) result.push(item);
    else if (
      state === "revisit" ||
      (state === "demonstrated" && result[index].state === "developing")
    )
      result[index] = item;
  };
  for (const raw of text.match(/[^.!?]+[.!?]?/g) ?? []) {
    const sentence = raw.trim();
    if (
      !sentence ||
      sentence.endsWith("?") ||
      /not sure|don.t know|maybe|whether|I wonder/i.test(sentence)
    )
      continue;
    if (/food.*(?:from|in) (?:the )?soil|plants? (?:get|take).*food.*soil/i.test(sentence)) {
      add("E04", "revisit", sentence);
      continue;
    }
    if (/(?:sunlight|light).*(?:turns? into|becomes?) (?:matter|material)/i.test(sentence)) {
      add("E12", "revisit", sentence);
      continue;
    }
    if (/plants? (?:do not|don't|never) (?:perform |carry out )?respir/i.test(sentence)) {
      add("C10", "revisit", sentence);
      continue;
    }
    const negative = /\b(?:not|never|doesn't|don't|isn't|cannot|can't|no|without)\b/i.test(
      sentence,
    );
    for (const concept of photosynthesis.concepts)
      if (terms[concept.id].test(sentence) && !negative) add(concept.id, "developing", sentence);
    for (const edge of photosynthesis.edges) {
      if (negative && edge.id !== "E12") continue;
      if (links[edge.id].every((pattern) => pattern.test(sentence))) {
        add(edge.id, "demonstrated", sentence);
        add(edge.from, "demonstrated", sentence);
        add(edge.to, "demonstrated", sentence);
      }
    }
  }
  return result;
}
