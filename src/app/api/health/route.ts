export const dynamic = "force-dynamic";

export function GET() {
  return Response.json({
    service: "teachback",
    instanceId: process.env.TEACHBACK_INSTANCE_ID ?? null,
  });
}
