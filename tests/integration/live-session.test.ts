import { afterEach, describe, expect, it, vi } from "vitest";
import { createRepository } from "@/lib/db/sqlite";
import { createSession, getSession, submitSessionTurn } from "@/features/session/service";
afterEach(() => vi.unstubAllGlobals());

describe("live session integration", () => {
  it("saves the generated question with validated evidence", async () => {
    vi.stubEnv("OPENAI_API_KEY", "test");
    vi.stubEnv("OPENAI_MODEL", "test-model");
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        Response.json({
          choices: [
            {
              message: {
                content: JSON.stringify({ question: "Where does the plant get its energy?" }),
              },
            },
          ],
        }),
      ),
    );
    const repo = createRepository(":memory:");
    const session = createSession(repo, {
      topicId: "photosynthesis",
      mode: "text",
      environment: "live",
    });
    const next = await submitSessionTurn(repo, session.id, {
      clientTurnId: "t1",
      expectedRevision: 0,
      text: "Light provides energy for photosynthesis.",
    });
    expect(next.question.text).toBe("Where does the plant get its energy?");
    expect(next.evidence.some((e) => e.elementId === "E01")).toBe(true);
    expect(getSession(repo, session.id).revision).toBe(1);
    repo.close();
    vi.unstubAllEnvs();
  });
  it("keeps the prior revision when the provider fails", async () => {
    vi.stubEnv("OPENAI_API_KEY", "test");
    vi.stubEnv("OPENAI_MODEL", "test-model");
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response("", { status: 503 })),
    );
    const repo = createRepository(":memory:");
    const session = createSession(repo, {
      topicId: "photosynthesis",
      mode: "text",
      environment: "live",
    });
    await expect(
      submitSessionTurn(repo, session.id, {
        clientTurnId: "t1",
        expectedRevision: 0,
        text: "Light provides energy.",
      }),
    ).rejects.toThrow();
    expect(getSession(repo, session.id).revision).toBe(0);
    repo.close();
    vi.unstubAllEnvs();
  });
});
