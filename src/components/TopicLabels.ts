import { photosynthesis } from "@/data/photosynthesis";

export function topicLabel(id: string) {
  const concept = photosynthesis.concepts.find((c) => c.id === id);
  if (concept) return concept.label;
  const edge = photosynthesis.edges.find((e) => e.id === id);
  if (!edge) return id === "transfer" ? "Transfer" : id;
  const from = photosynthesis.concepts.find((c) => c.id === edge.from)?.label;
  const to = photosynthesis.concepts.find((c) => c.id === edge.to)?.label;
  return `${from} · ${edge.label} · ${to}`;
}
