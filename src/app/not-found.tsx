import Link from "next/link";
export default function NotFound() {
  return (
    <div className="page-wrap narrow-page">
      <span className="eyebrow">Page unavailable</span>
      <h1>We couldn’t find that page</h1>
      <p>Return to your sessions or start a new teaching session.</p>
      <div className="action-row">
        <Link className="primary-button" href="/">
          Go home
        </Link>
        <Link className="secondary-button" href="/sessions">
          My sessions
        </Link>
      </div>
    </div>
  );
}
