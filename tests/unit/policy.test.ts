import { describe, expect, it } from "vitest";
import { nextQuestion } from "@/features/pedagogy/policy";

describe("question policy", () => {
  it("asks about a selected concept through a related link", () => {
    const q = nextQuestion([], "C02");
    expect(q.goalId).toBe("C02");
    expect(q.text).toMatch(/plant cell/i);
  });
  it("prioritizes revisits and returns one question", () => {
    const q = nextQuestion([
      {
        id: "e1",
        elementId: "E04",
        state: "revisit",
        turnId: "t1",
        excerpt: "Plants get food from soil.",
      },
    ]);
    expect(q.goalId).toBe("E04");
    expect(q.text.match(/\?/g)).toHaveLength(1);
  });
});
