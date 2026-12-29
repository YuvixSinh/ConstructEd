import test from "node:test";
import assert from "node:assert/strict";
import { prepareGraph, graphSummary, indexGraph, searchGraph } from "../static/graph-data.js";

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

test("text browser searches stored ideas and lists only real linked neighbours", () => {
  const view = prepareGraph({ nodes: [
    { id: "a", text: "Plants use sunlight", topic: "Biology", status: "active", activation: .5 },
    { id: "b", text: "Leaves absorb light", topic: "Biology", status: "doubted", activation: .9 },
    { id: "c", text: "Cells divide", topic: "Biology", status: "replaced", activation: .2 },
  ], edges: [{ source: "a", target: "b", weight: .7 }, { source: "a", target: "missing", weight: 1 }] });
  const index = indexGraph(view);
  assert.deepEqual(index.nodes.map((n) => n.id), ["b", "a", "c"]);
  assert.deepEqual(index.neighbours.get("a").map((link) => link.node.id), ["b"]);
  assert.equal(index.neighbours.get("b")[0].weight, .7);
  assert.deepEqual(searchGraph(index, "biology absorb").nodes.map((n) => n.id), ["b"]);
  assert.deepEqual(searchGraph(index, "doubted").nodes.map((n) => n.id), ["b"]);
  assert.equal(searchGraph(index, "absent").total, 0);
  assert.deepEqual(searchGraph(index, "", 1, 1).nodes.map((n) => n.id), ["a"]);
  assert.equal(searchGraph(index, "", 1, 1).next, 2);
});

test("text browser handles an empty or truncated view", () => {
  const empty = prepareGraph(null);
  assert.equal(searchGraph(indexGraph(empty)).total, 0);
  const limited = prepareGraph({ nodes: [{ id: "a" }, { id: "b" }], edges: [] }, { nodes: 1, edges: 1 });
  assert.equal(searchGraph(indexGraph(limited)).total, 1);
  assert.match(graphSummary(limited), /1 of 2 ideas/);
});
