import test from "node:test";
import assert from "node:assert/strict";
import * as THREE from "../static/vendor/three.module.min.js";

test("the vendored Three.js module exposes every brain renderer constructor", () => {
  for (const name of ["BufferAttribute", "BufferGeometry", "CapsuleGeometry", "Color", "DirectionalLight",
    "Float32BufferAttribute", "Group", "HemisphereLight", "InstancedMesh", "LineBasicMaterial", "LineSegments",
    "Mesh", "MeshBasicMaterial", "MeshStandardMaterial", "Object3D", "PerspectiveCamera", "QuadraticBezierCurve3",
    "Scene", "SphereGeometry", "TubeGeometry", "Vector3", "WebGLRenderer"]) {
    assert.equal(typeof THREE[name], "function", `Missing Three.js export ${name}`);
  }
});
