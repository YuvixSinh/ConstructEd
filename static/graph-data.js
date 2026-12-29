const LIMITS = { nodes: 2500, edges: 5000 };
const cachedViews = new WeakMap();
const number = (value) => Number.isFinite(Number(value)) ? Number(value) : 0;
const compareId = (a, b) => String(a) < String(b) ? -1 : String(a) > String(b) ? 1 : 0;

// A bounded visual view of the stored graph. No synthetic nodes or links are added.
export function prepareGraph(graph = {}, limits = LIMITS) {
  if (!graph || typeof graph !== "object") graph = {};
  if (limits === LIMITS && cachedViews.has(graph)) return cachedViews.get(graph);
  const nodes = [], ids = new Set();
  for (const node of graph.nodes || []) {
    if (node.id == null || ids.has(String(node.id))) continue;
    ids.add(String(node.id));
    nodes.push(node);
  }
  const edges = (graph.edges || []).filter((edge) => ids.has(String(edge.source)) && ids.has(String(edge.target)));
  const visibleNodes = nodes.length <= limits.nodes ? nodes : [...nodes].sort((a, b) =>
    number(b.activation) - number(a.activation) || compareId(a.id, b.id)).slice(0, limits.nodes);
  const visibleIds = new Set(visibleNodes.map((node) => String(node.id)));
  let visibleEdges = edges.filter((edge) => visibleIds.has(String(edge.source)) && visibleIds.has(String(edge.target)));
  if (visibleEdges.length > limits.edges) {
    visibleEdges = visibleEdges.sort((a, b) => number(b.weight) - number(a.weight) ||
      compareId(a.source, b.source) || compareId(a.target, b.target)).slice(0, limits.edges);
  }
  const view = { nodes: visibleNodes, edges: visibleEdges,
    totalNodes: graph.total_nodes ?? nodes.length, totalEdges: graph.total_edges ?? edges.length };
  if (limits === LIMITS) cachedViews.set(graph, view);
  return view;
}

// The text browser uses the same bounded data as the 3D view.
export function indexGraph(view) {
  const byId = new Map(view.nodes.map((node) => [String(node.id), node]));
  const neighbours = new Map([...byId.keys()].map((id) => [id, []]));
  for (const edge of view.edges) {
    const a = String(edge.source), b = String(edge.target);
    if (a === b || !byId.has(a) || !byId.has(b)) continue;
    neighbours.get(a).push({ node: byId.get(b), weight: number(edge.weight) });
    neighbours.get(b).push({ node: byId.get(a), weight: number(edge.weight) });
  }
  for (const links of neighbours.values()) links.sort((a, b) => b.weight - a.weight || compareId(a.node.id, b.node.id));
  const nodes = [...byId.values()].sort((a, b) => number(b.activation) - number(a.activation) || compareId(a.id, b.id));
  return { nodes, byId, neighbours };
}

export function searchGraph(index, query = "", offset = 0, limit = 30) {
  const terms = query.toLowerCase().trim().split(/\s+/).filter(Boolean);
  const matches = terms.length ? index.nodes.filter((node) => {
    const status = node.status === "doubted" ? "needs review" : "";
    const text = [node.text, node.topic, node.subject, node.level, node.status, status].filter(Boolean).join(" ").toLowerCase();
    return terms.every((term) => text.includes(term));
  }) : index.nodes;
  const start = Math.max(0, offset), size = Math.max(1, limit);
  return { nodes: matches.slice(start, start + size), total: matches.length, next: start + size < matches.length ? start + size : null };
}

export function graphSummary(view) {
  const { nodes, edges, totalNodes, totalEdges } = view;
  if (nodes.length !== totalNodes || edges.length !== totalEdges) {
    return `Showing ${nodes.length} of ${totalNodes} ideas · ${edges.length} of ${totalEdges} links`;
  }
  return `${nodes.length} ${nodes.length === 1 ? "idea" : "ideas"} · ${edges.length} ${edges.length === 1 ? "link" : "links"}`;
}
