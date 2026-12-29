const LIMITS = { nodes: 2500, edges: 5000 };
const cachedViews = new WeakMap();
const number = (value) => Number.isFinite(Number(value)) ? Number(value) : 0;
const compareId = (a, b) => String(a) < String(b) ? -1 : String(a) > String(b) ? 1 : 0;

// A bounded visual view of the stored graph. No synthetic nodes or links are added.
export function prepareGraph(graph = {}, limits = LIMITS) {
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

export function graphSummary(view) {
  const { nodes, edges, totalNodes, totalEdges } = view;
  if (nodes.length !== totalNodes || edges.length !== totalEdges) {
    return `Showing ${nodes.length} of ${totalNodes} ideas · ${edges.length} of ${totalEdges} links`;
  }
  return `${nodes.length} ${nodes.length === 1 ? "idea" : "ideas"} · ${edges.length} ${edges.length === 1 ? "link" : "links"}`;
}
