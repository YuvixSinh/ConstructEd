import { Preferences } from "@/components/Preferences";
import Link from "next/link";
export const metadata = { title: "Accessibility settings · TeachBack" };
export default function SettingsPage() {
  return (
    <div className="page-wrap narrow-page">
      <span className="eyebrow">Website preferences</span>
      <h1>Accessibility settings</h1>
      <p className="page-intro">Adjust the reading and speech experience for this browser.</p>
      <Preferences />
      <p className="muted">
        Your preferences are saved locally. <Link href="/sessions">Manage your sessions</Link>.
      </p>
    </div>
  );
}
