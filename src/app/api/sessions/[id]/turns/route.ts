import { turnSchema } from "@/lib/contracts";
import { getRepository } from "@/lib/db/sqlite";
import { respond, type IdContext } from "@/lib/http";
import { submitSessionTurn } from "@/features/session/service";
export const runtime = "nodejs";
export function POST(request: Request, { params }: IdContext) {
  return respond(async () => {
    const { id } = await params;
    return {
      session: await submitSessionTurn(getRepository(), id, turnSchema.parse(await request.json())),
    };
  });
}
