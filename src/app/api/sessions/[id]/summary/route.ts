import { z } from "zod";
import { getRepository } from "@/lib/db/sqlite";
import { respond, type IdContext } from "@/lib/http";
import { buildReport } from "@/features/assessment/service";
export const runtime = "nodejs";
export function POST(request: Request, { params }: IdContext) {
  return respond(async () => {
    const body = z
      .object({ revision: z.number().int().nonnegative().optional() })
      .parse(await request.json());
    return { report: buildReport(getRepository(), (await params).id, body.revision) };
  });
}
