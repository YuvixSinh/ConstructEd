// Pip's brain in 3D. Ideas with a reason light up connected neurons; bare facts light up one lone neuron.
import * as THREE from "./vendor/three.module.min.js";
import { prepareGraph } from "./graph-data.js";
import { createBrainAccess } from "./brain-access.js";

const INK = new THREE.Color("#4f46e5"), FACT = new THREE.Color("#e08a00"), DOUBT = new THREE.Color("#c2410c"), IDLE = new THREE.Color("#b9b6dc");
const still = matchMedia("(prefers-reduced-motion: reduce)");

// A repeatable random source, so the same lesson always grows the same brain.
let seed = 7;
const rand = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;

// ---------- brain shape ----------
const hash = (x, y, z) => { const s = Math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453; return s - Math.floor(s); };
function noise(x, y, z) {
  const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z), f = (t) => t * t * (3 - 2 * t);
  const u = f(x - i), v = f(y - j), w = f(z - k), mix = (a, b, t) => a + (b - a) * t;
  const g = (a, b, c) => hash(i + a, j + b, k + c);
  return mix(mix(mix(g(0, 0, 0), g(1, 0, 0), u), mix(g(0, 1, 0), g(1, 1, 0), u), v),
    mix(mix(g(0, 0, 1), g(1, 0, 1), u), mix(g(0, 1, 1), g(1, 1, 1), u), v), w) * 2 - 1;
}
const smooth = (a, b, t) => { t = Math.min(1, Math.max(0, (t - a) / (b - a))); return t * t * (3 - 2 * t); };
function cortex(d) { // direction -> [point, fold depth 0..1]
  const side = Math.sign(d.x) || 1, p = d.clone().multiplyScalar(4.4);
  p.x += side * 9; // the two halves fold differently
  const wx = noise(p.x * .8, p.y * .8, p.z * .8), wy = noise(p.y * .8 + 5, p.z * .8, p.x * .8);
  const fold = Math.pow(Math.min(1, Math.abs(noise(p.x + wx * 1.5, p.y + wy * 1.5, p.z + wx)) * 3.6), .6);
  let r = .92 + .085 * fold;
  r -= .3 * Math.exp(-Math.pow(d.x / .085, 2)) * smooth(-.35, .15, d.y); // the gap between the halves
  const temple = Math.exp(-(Math.pow((Math.abs(d.x) - .72) / .3, 2) + Math.pow((d.y + .42) / .26, 2) + Math.pow((d.z - .3) / .42, 2)));
  r += .13 * temple;
  const v = new THREE.Vector3(d.x * .84, d.y * (d.y < 0 ? .6 : .8), d.z * 1.1).multiplyScalar(r);
  return [v, fold];
}
function shell(detail, place) {
  const g = new THREE.SphereGeometry(1, detail, Math.round(detail * .7)), pos = g.attributes.position, col = new Float32Array(pos.count * 3);
  const deep = new THREE.Color("#6d64d0"), high = new THREE.Color("#efedff"), c = new THREE.Color(), d = new THREE.Vector3();
  const normals = new Float32Array(pos.count * 3), a = new THREE.Vector3(), b = new THREE.Vector3(), t = new THREE.Vector3(), e = .012;
  for (let i = 0; i < pos.count; i++) {
    d.fromBufferAttribute(pos, i).normalize();
    const [v, fold] = place(d);
    // Smooth normals, measured from the surface itself.
    t.set(Math.abs(d.y) > .9 ? 1 : 0, Math.abs(d.y) > .9 ? 0 : 1, 0); a.crossVectors(d, t).normalize(); b.crossVectors(d, a).normalize();
    const p1 = place(d.clone().addScaledVector(a, e).normalize())[0].sub(v), p2 = place(d.clone().addScaledVector(b, e).normalize())[0].sub(v);
    const n = p1.cross(p2).normalize(); if (n.dot(d) < 0) n.negate();
    n.toArray(normals, i * 3); v.toArray(pos.array, i * 3);
    c.copy(deep).lerp(high, fold).toArray(col, i * 3);
  }
  g.setAttribute("color", new THREE.BufferAttribute(col, 3));
  g.setAttribute("normal", new THREE.BufferAttribute(normals, 3));
  return g;
}

export function createBrain() {
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "low-power" });
  } catch {
    document.body.classList.add("no-brain");
    const access = createBrainAccess({ rotate() {}, reset() {}, toggle() {}, has3d: false });
    return {
      is3d: false,
      show(where) { access.attach(where); access.update(null); },
      showGraph(where, graph) { access.attach(where); access.update(prepareGraph(graph)); },
    };
  }
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.domElement.setAttribute("role", "img");
  renderer.domElement.setAttribute("aria-label", "Interactive 3D brain. Use left and right arrow keys to rotate.");
  renderer.domElement.tabIndex = 0;
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, 1, .1, 20), body = new THREE.Group();
  camera.position.set(0, .35, 4.3); camera.lookAt(0, -.05, 0);
  scene.add(body, new THREE.HemisphereLight("#ffffff", "#b8b2ff", 2.1));
  const sun = new THREE.DirectionalLight("#ffffff", 2.2); sun.position.set(-2, 3, 3); scene.add(sun);

  const skin = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .55, transparent: true, opacity: .62 });
  // Draw depth first, so only the nearest surface shows through the glassy skin.
  const depth = new THREE.MeshBasicMaterial({ colorWrite: false });
  const solid = (g) => { const m = new THREE.Mesh(g, skin), pre = new THREE.Mesh(g, depth); m.renderOrder = 1; m.add(pre); return m; };
  body.add(solid(shell(innerWidth < 821 ? 150 : 210, cortex)));
  body.add(solid(shell(80, (d) => {
    const fold = .5 + .5 * Math.sin(d.y * 26);
    return [new THREE.Vector3(d.x * .5, d.y * .27 - .56, d.z * .34 - .66).addScaledVector(d, .018 * fold), fold];
  })));
  const stem = new THREE.Mesh(new THREE.CapsuleGeometry(.115, .4, 6, 20), new THREE.MeshStandardMaterial({ color: "#cfcaf5", roughness: .6, transparent: true, opacity: .6 }));
  stem.renderOrder = 1; stem.position.set(0, -.76, -.36); stem.rotation.x = .3; body.add(stem);

  // ---------- neurons ----------
  const spots = [];
  while (spots.length < 130) {
    const d = new THREE.Vector3(rand() * 2 - 1, rand() * 1.6 - .6, rand() * 2 - 1).normalize();
    const p = cortex(d)[0].multiplyScalar(.62 + rand() * .32);
    if (Math.abs(p.x) > .07 && spots.every((q) => q.distanceTo(p) > .15)) spots.push(p);
    else if (rand() < .002) break;
  }
  const near = spots.map((p, i) => spots.map((q, j) => [q.distanceTo(p), j]).filter(([, j]) => j !== i).sort((x, y) => x[0] - y[0]).map(([, j]) => j));
  const order = []; // hubs spread across the brain, each far from those already used
  while (order.length < 40) {
    let best = 0, far = -1;
    spots.forEach((p, i) => { const m = order.length ? Math.min(...order.map((o) => spots[o].distanceTo(p))) : p.z + p.y; if (!order.includes(i) && m > far) { far = m; best = i; } });
    order.push(best);
  }
  const dot = new THREE.SphereGeometry(1, 14, 10);
  const cells = spots.map((p) => {
    const m = new THREE.Mesh(dot, new THREE.MeshBasicMaterial({ color: IDLE, transparent: true, opacity: .45, depthTest: false }));
    m.position.copy(p); m.renderOrder = 3; m.userData = { size: .012, goal: .012, tint: IDLE, fade: .45 };
    m.scale.setScalar(.012); body.add(m);
    return m;
  });
  const wires = new Map(); // "from-to" -> wire
  const graphBody = new THREE.Group();
  graphBody.visible = false;
  body.add(graphBody);
  const graphDot = new THREE.SphereGeometry(1, 8, 6);
  let graphSignature = "";
  function graphPosition(id) {
    let seed = 2166136261;
    for (const char of String(id)) seed = Math.imul(seed ^ char.charCodeAt(0), 16777619) >>> 0;
    const random = () => { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return seed / 4294967296; };
    const direction = new THREE.Vector3(random() * 2 - 1, random() * 1.6 - .6, random() * 2 - 1).normalize();
    return cortex(direction)[0].multiplyScalar(.64 + random() * .28);
  }
  function renderGraph(graph) {
    const view = prepareGraph(graph);
    const signature = JSON.stringify([
      view.nodes.map((n) => [n.id, n.status, n.activation]),
      view.edges.map((e) => [e.source, e.target, e.weight]),
    ]);
    if (signature === graphSignature) return;
    graphSignature = signature;
    for (const child of [...graphBody.children]) {
      graphBody.remove(child);
      child.dispose?.();
      if (child.geometry !== graphDot) child.geometry.dispose();
      child.material.dispose();
    }
    const positions = new Map();
    if (view.nodes.length) {
      const material = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: .95, depthTest: false });
      const mesh = new THREE.InstancedMesh(graphDot, material, view.nodes.length), transform = new THREE.Object3D();
      mesh.renderOrder = 3;
      view.nodes.forEach((item, index) => {
        const position = graphPosition(item.id);
        const tint = item.status === "doubted" ? DOUBT : item.status === "replaced" ? FACT : INK;
        const size = .025 + .02 * Math.max(0, Math.min(1, Number(item.activation) || 0));
        transform.position.copy(position); transform.scale.setScalar(size); transform.updateMatrix();
        mesh.setMatrixAt(index, transform.matrix); mesh.setColorAt(index, tint);
        positions.set(String(item.id), position);
      });
      mesh.instanceMatrix.needsUpdate = true;
      mesh.instanceColor.needsUpdate = true;
      graphBody.add(mesh);
    }
    const vertices = [], colors = [], color = new THREE.Color();
    for (const edge of view.edges) {
      const a = positions.get(String(edge.source)), b = positions.get(String(edge.target));
      if (!a || !b || a.equals(b)) continue;
      const middle = a.clone().add(b).multiplyScalar(.54);
      const weight = Math.max(0, Math.min(1, Number(edge.weight) || 0));
      color.copy(IDLE).lerp(INK, weight);
      const point = (t) => a.clone().multiplyScalar((1 - t) ** 2)
        .addScaledVector(middle, 2 * (1 - t) * t).addScaledVector(b, t * t);
      for (let i = 0; i < 5; i++) {
        point(i / 5).toArray(vertices, vertices.length);
        point((i + 1) / 5).toArray(vertices, vertices.length);
        colors.push(color.r, color.g, color.b, color.r, color.g, color.b);
      }
    }
    if (vertices.length) {
      const geometry = new THREE.BufferGeometry();
      geometry.setAttribute("position", new THREE.Float32BufferAttribute(vertices, 3));
      geometry.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
      const line = new THREE.LineSegments(geometry, new THREE.LineBasicMaterial({
        vertexColors: true, transparent: true, opacity: .85, depthTest: false,
      }));
      line.renderOrder = 2; graphBody.add(line);
    }
  }
  function wire(i, j) {
    const a = spots[i], b = spots[j], mid = a.clone().add(b).multiplyScalar(.5).multiplyScalar(1.08);
    const g = new THREE.TubeGeometry(new THREE.QuadraticBezierCurve3(a, mid, b), 16, .0085, 6);
    const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: INK, transparent: true, opacity: .8, depthTest: false }));
    m.renderOrder = 2; m.userData = { grown: 0, goal: 1, count: g.index.count };
    g.setDrawRange(0, 0); body.add(m);
    return m;
  }

  function learn(items) {
    const lit = new Map(), links = new Set(), hubs = [];
    const link = (i, j) => links.add(i < j ? `${i}-${j}` : `${j}-${i}`);
    for (const item of items) {
      const hub = order[(Number(item.id.slice(1)) * 7) % order.length];
      if (item.kind !== "idea") { lit.set(hub, item.kind === "fact" ? [.034, FACT] : [.034, DOUBT]); continue; }
      lit.set(hub, [.046, INK]);
      const friends = near[hub].slice(0, 5);
      friends.forEach((f, k) => { if (!lit.has(f)) lit.set(f, [.024, INK]); link(hub, f); if (k) link(friends[k - 1], f); });
      const closest = [...hubs].sort((x, y) => spots[x].distanceTo(spots[hub]) - spots[y].distanceTo(spots[hub])).slice(0, 2);
      closest.forEach((h) => link(hub, h));
      hubs.push(hub);
    }
    cells.forEach((c, i) => { const [size, tint] = lit.get(i) || [.012, IDLE]; Object.assign(c.userData, { goal: size, tint, fade: lit.has(i) ? 1 : .45 }); });
    for (const key of links) if (!wires.has(key)) wires.set(key, wire(...key.split("-").map(Number)));
    for (const [key, w] of wires) w.userData.goal = links.has(key) ? 1 : 0;
  }

  // ---------- drawing ----------
  let host = null, visible = false, frame = 0, last = 0, turn = -.65, drag = null, paused = false;
  const animating = () => !paused && !still.matches;
  const access = createBrainAccess({
    has3d: true,
    rotate(delta) { turn += delta; draw(); },
    reset() { turn = -.65; draw(); },
    toggle() { paused = !paused; access.motion(paused, still.matches); draw(); },
  });
  access.motion(paused, still.matches);
  function tick(now) {
    frame = 0;
    if (graphBody.visible && animating() && now - last < 32) { draw(); return; }
    const dt = Math.min(.05, (now - last) / 1000 || .016), k = still.matches ? 1 : 1 - Math.exp(-dt * 4);
    last = now;
    if (animating() && drag === null) turn += dt * .22;
    body.rotation.y = turn;
    let moving = false;
    if (!graphBody.visible) cells.forEach((c, i) => {
      const u = c.userData;
      u.size += (u.goal - u.size) * k; moving ||= Math.abs(u.goal - u.size) > 1e-4;
      const beat = u.goal > .02 && animating() ? 1 + .1 * Math.sin(now / 420 + i) : 1;
      c.scale.setScalar(u.size * beat); c.material.color.lerp(u.tint, k); c.material.opacity += (u.fade - c.material.opacity) * k;
    });
    if (!graphBody.visible) for (const [key, w] of wires) {
      const u = w.userData;
      u.grown = still.matches ? u.goal : u.grown + Math.sign(u.goal - u.grown) * Math.min(Math.abs(u.goal - u.grown), dt * .9);
      w.geometry.setDrawRange(0, Math.floor((u.count * u.grown) / 36) * 36);
      if (!u.goal && u.grown === 0) { body.remove(w); w.geometry.dispose(); w.material.dispose(); wires.delete(key); }
    }
    renderer.render(scene, camera);
    if (animating() || moving) draw();
  }
  function draw() { if (!frame && visible && !document.hidden) frame = requestAnimationFrame(tick); }
  function fit() {
    if (!host?.clientWidth) return;
    renderer.setSize(host.clientWidth, host.clientHeight, false);
    camera.aspect = host.clientWidth / host.clientHeight; camera.updateProjectionMatrix(); draw();
  }
  const seen = new IntersectionObserver((e) => { visible = e.at(-1).isIntersecting; draw(); });
  seen.observe(renderer.domElement);
  const sized = new ResizeObserver(fit);
  document.addEventListener("visibilitychange", draw);
  still.addEventListener("change", () => { access.motion(paused, still.matches); draw(); });
  const node = renderer.domElement;
  node.addEventListener("pointerdown", (e) => { drag = e.clientX; node.setPointerCapture(e.pointerId); });
  node.addEventListener("pointermove", (e) => { if (drag !== null) { turn += (e.clientX - drag) * .012; drag = e.clientX; draw(); } });
  for (const end of ["pointerup", "pointercancel"]) node.addEventListener(end, () => { drag = null; draw(); });
  node.addEventListener("keydown", (event) => {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    event.preventDefault();
    turn += event.key === "ArrowLeft" ? -.25 : .25;
    draw();
  });

  function place(where) {
    if (host !== where) { host = where; sized.disconnect(); where.append(node); sized.observe(where); fit(); }
    access.attach(where);
  }
  return {
    is3d: true,
    show(where, items) {
      place(where);
      access.update(null);
      graphBody.visible = false;
      cells.forEach((cell) => { cell.visible = true; });
      for (const wire of wires.values()) wire.visible = true;
      learn(items); draw();
    },
    showGraph(where, graph) {
      place(where);
      access.update(prepareGraph(graph));
      cells.forEach((cell) => { cell.visible = false; });
      for (const wire of wires.values()) wire.visible = false;
      renderGraph(graph); graphBody.visible = true; draw();
    },
  };
}
