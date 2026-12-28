import type { Evidence, Question, Session } from "@/lib/contracts";
import { coreLinks, photosynthesis } from "@/data/photosynthesis";
const prompts: Record<string, string> = {
  E01: "What does sunlight provide to photosynthesis?",
  E02: "What does chlorophyll do with light?",
  E03: "Where does photosynthesis usually happen in a plant cell?",
  E04: "Where does the carbon in plant sugar come from?",
  E05: "Where does the oxygen released during photosynthesis come from?",
  E06: "What material does water contribute to photosynthesis?",
  E07: "What does the plant make during photosynthesis?",
  E08: "What gas is released during photosynthesis?",
  E09: "How is energy stored in the sugar a plant makes?",
  E10: "How does a plant use sugar during cellular respiration?",
  E11: "How is photosynthesis different from cellular respiration?",
  E12: "How is the role of light different from the role of matter?",
  C10: "How might a plant use the sugars it makes?",
};
const conceptLinks: Record<string, string> = {
  C01: "E01",
  C02: "E03",
  C03: "E02",
  C04: "E01",
  C05: "E06",
  C06: "E04",
  C07: "E07",
  C08: "E08",
  C09: "E12",
  C10: "E10",
  C11: "E09",
};
export function nextQuestion(
  evidence: Evidence[],
  goalId?: string,
  phase: Session["phase"] = "teaching",
): Question {
  const latest = new Map(evidence.map((e) => [e.elementId, e.state]));
  const selectedLink = goalId && conceptLinks[goalId];
  if (goalId && selectedLink && latest.get(goalId) !== "demonstrated")
    return { text: prompts[selectedLink], type: "relationship", goalId };
  const revisit = [...latest].find(([, s]) => s === "revisit")?.[0];
  if (revisit) return { text: prompts[revisit] ?? prompts.E04, type: "revisit", goalId: revisit };
  if (phase === "transfer")
    return {
      text: "What would happen to sugar production if a plant had water and carbon dioxide but no light?",
      type: "transfer",
      goalId: "transfer",
    };
  if (phase === "synthesis")
    return {
      text: "How would you explain the whole process in your own words?",
      type: "synthesis",
      goalId: "synthesis",
    };
  const goal =
    goalId &&
    photosynthesis.edges.some((e) => e.id === goalId) &&
    latest.get(goalId) !== "demonstrated"
      ? goalId
      : (coreLinks.find((id) => latest.get(id) !== "demonstrated") ?? "E01");
  return { text: prompts[goal] ?? prompts.E01, type: "relationship", goalId: goal };
}
export function coreComplete(evidence: Evidence[]): boolean {
  const latest = new Map(evidence.map((e) => [e.elementId, e.state]));
  return coreLinks.every((id) => latest.get(id) === "demonstrated");
}
