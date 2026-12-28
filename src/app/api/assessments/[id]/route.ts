import { AppError } from "@/lib/contracts";
import { getRepository } from "@/lib/db/sqlite";
import { respond, type IdContext } from "@/lib/http";
export const runtime = "nodejs";
export const dynamic = "force-dynamic";
export function GET(_request: Request, { params }: IdContext) {
  return respond(async () => {
    const assessment = getRepository().getAssessment((await params).id);
    if (!assessment) throw new AppError("NOT_FOUND", "Assessment not found.", 404);
    return { assessment };
  });
}
