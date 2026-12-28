import { randomUUID } from "node:crypto";
import { mkdirSync, rmSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { createRepository } from "@/lib/db/sqlite";
import { createSession, getSession, submitTurn } from "@/features/session/service";
import { buildAssessment, buildReport } from "@/features/assessment/service";

describe("complete deterministic learning loop", () => {
  it("persists teaching, transfer, synthesis, checks and targeted reteaching", () => {
    mkdirSync(".local", { recursive: true });
    const path = ".local/test-loop-" + randomUUID() + ".sqlite";
    let repo = createRepository(path);
    try {
      let session = createSession(repo, {
        topicId: "photosynthesis",
        mode: "text",
        environment: "demo",
      });
      const send = (text: string, goalId?: string) => {
        session = submitTurn(repo, session.id, {
          clientTurnId: randomUUID(),
          expectedRevision: session.revision,
          text,
          goalId,
        });
      };
      for (const explanation of [
        "Light provides energy for photosynthesis.",
        "Carbon dioxide supplies carbon for sugar.",
        "Water is a material input to photosynthesis.",
        "Photosynthesis makes sugar.",
        "Photosynthesis releases oxygen.",
        "Sugar stores chemical energy.",
        "Light provides energy and is not matter.",
      ])
        send(explanation);
      expect(session.phase).toBe("transfer");
      send("Without light, sugar production stops because light supplies energy.");
      expect(session.phase).toBe("synthesis");
      send("Photosynthesis uses light energy to make sugar from water and carbon dioxide.");
      expect(session.phase).toBe("complete");
      const report = buildReport(repo, session.id, session.revision);
      expect(report.complete).toBe(true);
      expect(report.transferComplete).toBe(true);
      const check = buildAssessment(repo, session.id, session.revision);
      for (const id of ["E01", "E04", "E06", "E07", "E08", "E09", "E12", "transfer"])
        expect(check.items.find((i) => i.elementId === id)?.supported).toBe(true);
      const previousRevision = session.revision;
      send("I am not sure.", "E02");
      expect(session.phase).toBe("teaching");
      expect(session.question.goalId).toBe("E02");
      send("Chlorophyll absorbs light.");
      expect(session.evidence.find((e) => e.elementId === "E02")?.state).toBe("demonstrated");
      expect(session.revision).toBe(previousRevision + 2);
      expect(session.phase).toBe("complete");
      repo.close();
      repo = createRepository(path);
      expect(getSession(repo, session.id)).toEqual(session);
      expect(repo.getAssessment(check.id)).toEqual(check);
      expect(check.revision).toBe(previousRevision);
    } finally {
      repo.close();
      rmSync(path, { force: true });
    }
  });
});
