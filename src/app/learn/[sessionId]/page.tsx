import { Workspace } from "@/components/Workspace";
export const metadata = { title: "Teaching workspace · TeachBack" };
export default async function LearnPage({ params }: { params: Promise<{ sessionId: string }> }) {
  const { sessionId } = await params;
  return <Workspace sessionId={sessionId} />;
}
