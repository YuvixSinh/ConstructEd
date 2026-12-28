import { assessmentSchema } from "@/lib/contracts";
import { getRepository } from "@/lib/db/sqlite";
import { respond } from "@/lib/http";
import { buildAssessment } from "@/features/assessment/service";
export const runtime = "nodejs";
export function POST(request: Request) {
  return respond(async () => {
    const data = assessmentSchema.parse(await request.json());
    return { assessment: buildAssessment(getRepository(), data.sessionId, data.revision) };
  });
}
