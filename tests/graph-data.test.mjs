import test from "node:test";
import assert from "node:assert/strict";
import { prepareGraph, graphSummary } from "../static/graph-data.js";

test("keeps real nodes and weighted edges for a small graph", () => {
  const graph = { nodes: [{ id: "a", activation: .4 }, { id: "b", activation: .8 }],
    edges: [{ source: "a", target: "b", weight: .7 }] };
  const view = prepareGraph(graph);
  assert.deepEqual(view.nodes, graph.nodes);
  assert.deepEqual(view.edges, graph.edges);
  assert.equal(graphSummary(view), "2 ideas · 1 link");
});

test("limits large views to the strongest real nodes and connected links", () => {
  const graph = { nodes: [{ id: "a", activation: .1 }, { id: "b", activation: .8 }, { id: "c", activation: .9 }],
    edges: [{ source: "a", target: "b", weight: 1 }, { source: "b", target: "c", weight: .7 }] };
  const view = prepareGraph(graph, { nodes: 2, edges: 1 });
  assert.deepEqual(view.nodes.map((n) => n.id), ["c", "b"]);
  assert.deepEqual(view.edges, [graph.edges[1]]);
  assert.equal(graphSummary(view), "Showing 2 of 3 ideas · 1 of 2 links");
});
