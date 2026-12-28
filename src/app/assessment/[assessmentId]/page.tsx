import { AssessmentView } from "@/components/AssessmentView";
export const metadata = { title: "Bot Knowledge Check · TeachBack" };
export default async function AssessmentPage({
  params,
}: {
  params: Promise<{ assessmentId: string }>;
}) {
  const { assessmentId } = await params;
  return <AssessmentView assessmentId={assessmentId} />;
}
