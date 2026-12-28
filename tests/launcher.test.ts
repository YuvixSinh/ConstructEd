import { describe, expect, it } from "vitest";
import { parsePort, isInstanceState } from "../scripts/launcher-state.mjs";

describe("launcher state", () => {
  it("accepts only valid TCP ports", () => {
    expect(parsePort(undefined)).toBe(3000);
    expect(parsePort("4321")).toBe(4321);
    for (const port of ["0", "65536", "abc", "12.5"]) {
      expect(() => parsePort(port)).toThrow();
    }
  });

  it("recognizes complete instance records", () => {
    expect(isInstanceState({ pid: 42, port: 3000, instanceId: "abc" })).toBe(true);
    expect(isInstanceState({ pid: 42, port: 3000 })).toBe(false);
    expect(isInstanceState({ pid: 0, port: 3000, instanceId: "abc" })).toBe(false);
  });
});
