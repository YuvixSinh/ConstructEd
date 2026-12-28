import { liveAvailable } from "@/lib/ai/live";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export function GET() {
  return Response.json({ liveAvailable: liveAvailable() });
}
