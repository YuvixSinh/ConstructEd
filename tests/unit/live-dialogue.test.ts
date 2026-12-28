import { describe, expect, it, vi } from "vitest";
import { createLiveDialogue, liveAvailable } from "@/lib/ai/live";
const question = {
  text: "What does sunlight provide to photosynthesis?",
  type: "relationship",
  goalId: "E01",
};
describe("live dialogue adapter", () => {
  it("requires both configuration values", () => {
    expect(liveAvailable({})).toBe(false);
    expect(liveAvailable({ OPENAI_API_KEY: "test", OPENAI_MODEL: "test-model" })).toBe(true);
  });
  it("returns a validated single question", async () => {
    const fetcher = vi.fn(async () =>
      Response.json({
        choices: [
          {
            message: {
              content: JSON.stringify({ question: "How does light help the plant make sugar?" }),
            },
          },
        ],
      }),
    );
    const reply = await createLiveDialogue({
      apiKey: "test",
      model: "test-model",
      fetcher: fetcher as typeof fetch,
    })(question, "Light provides energy.");
    expect(reply).toEqual({ ...question, text: "How does light help the plant make sugar?" });
    expect(fetcher).toHaveBeenCalledOnce();
  });
  it("reports provider failures and rejects malformed replies", async () => {
    const failing = vi.fn(async () => new Response("", { status: 503 }));
    await expect(
      createLiveDialogue({ apiKey: "test", model: "test-model", fetcher: failing as typeof fetch })(
        question,
        "Text",
      ),
    ).rejects.toThrow();
    const invalid = vi.fn(async () =>
      Response.json({
        choices: [{ message: { content: JSON.stringify({ question: "Why? How?" }) } }],
      }),
    );
    await expect(
      createLiveDialogue({ apiKey: "test", model: "test-model", fetcher: invalid as typeof fetch })(
        question,
        "Text",
      ),
    ).rejects.toThrow();
  });
});
