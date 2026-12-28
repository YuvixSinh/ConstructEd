import { createSessionSchema } from "@/lib/contracts";
import { getRepository } from "@/lib/db/sqlite";
import { respond } from "@/lib/http";
import { createSession } from "@/features/session/service";
export const runtime = "nodejs";
export const dynamic = "force-dynamic";
export function GET() {
  return respond(() => ({ sessions: getRepository().list() }));
}
export function POST(request: Request) {
  return respond(async () => ({
    session: createSession(getRepository(), createSessionSchema.parse(await request.json())),
  }));
}
