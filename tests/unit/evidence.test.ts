import { describe, expect, it } from "vitest";
import { evaluateTurn } from "@/features/evidence/evaluate";

describe("photosynthesis evidence", () => {
  it("distinguishes a named term from an explained relationship", () => {
    expect(
      evaluateTurn("Plants use sunlight.", "t1").some(
        (e) => e.elementId === "E01" && e.state === "demonstrated",
      ),
    ).toBe(false);
    expect(evaluateTurn("Light gives the plant energy to make sugar.", "t2")).toEqual(
      expect.arrayContaining([
        expect.objectContaining({ elementId: "E01", state: "demonstrated", turnId: "t2" }),
      ]),
    );
  });
  it("marks a misconception and avoids treating questions as explanations", () => {
    expect(evaluateTurn("Plants get food from soil.", "t3")).toEqual(
      expect.arrayContaining([expect.objectContaining({ state: "revisit" })]),
    );
    expect(
      evaluateTurn("Does sunlight turn into matter?", "t4").some((e) => e.state === "demonstrated"),
    ).toBe(false);
  });
  it("keeps exact source excerpts", () => {
    const text = "Carbon dioxide supplies carbon for sugar.";
    const evidence = evaluateTurn(text, "t5");
    expect(evidence.some((e) => e.elementId === "E04" && e.state === "demonstrated")).toBe(true);
    expect(evidence.every((e) => text.includes(e.excerpt))).toBe(true);
  });
});
