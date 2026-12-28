import { AppError } from "@/lib/contracts";
import { getRepository } from "@/lib/db/sqlite";
import { respond, type IdContext } from "@/lib/http";
import { getSession } from "@/features/session/service";
export const runtime = "nodejs";
export const dynamic = "force-dynamic";
export function GET(_request: Request, { params }: IdContext) {
  return respond(async () => ({ session: getSession(getRepository(), (await params).id) }));
}
export function DELETE(_request: Request, { params }: IdContext) {
  return respond(async () => {
    const id = (await params).id;
    if (!getRepository().delete(id)) throw new AppError("NOT_FOUND", "Session not found.", 404);
    return { deleted: true };
  });
}
