import { ReportView } from "@/components/ReportView";
export const metadata = { title: "Private reflection · TeachBack" };
export default async function SummaryPage({ params }: { params: Promise<{ sessionId: string }> }) {
  const { sessionId } = await params;
  return <ReportView sessionId={sessionId} />;
}
