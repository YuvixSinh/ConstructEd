import Link from "next/link";
import { BotanicalArt } from "@/components/BotanicalArt";
import { Icon, type IconName } from "@/components/Icon";
import { ResumeLink } from "@/components/ResumeLink";

const steps: { icon: IconName; title: string; text: string; number: string }[] = [
  {
    icon: "text",
    number: "01",
    title: "Teach your partner",
    text: "Explain a topic in your own words. Your curious beginner asks one question at a time.",
  },
  {
    icon: "network",
    number: "02",
    title: "Watch ideas connect",
    text: "Explore your Brain, Tree and Map. Every demonstrated link points back to your words.",
  },
  {
    icon: "check",
    number: "03",
    title: "Check and reflect",
    text: "See what your partner can explain and choose an idea to revisit.",
  },
];

export default function HomePage() {
  return (
    <div className="page-wrap home-page">
      <section className="hero">
        <div className="hero-copy">
          <span className="hero-kicker">
            <Icon name="leaf" /> Learning by teaching
          </span>
          <h1>Teach it. Watch it grow.</h1>
          <p>
            Explain an idea to a curious AI beginner, see your understanding take shape, and
            discover what to explore next.
          </p>
          <div className="hero-actions">
            <Link className="primary-button hero-button" href="/topics">
              Start teaching <Icon name="arrow" />
            </Link>
            <ResumeLink />
          </div>
          <span className="hero-note">
            <Icon name="shield" /> Private practice · No account needed
          </span>
        </div>
        <BotanicalArt className="hero-art" />
      </section>
      <section className="how-section" aria-labelledby="how-heading">
        <div className="section-heading">
          <div>
            <span className="eyebrow">The learning loop</span>
            <h2 id="how-heading">How TeachBack works</h2>
          </div>
        </div>
        <div className="step-grid">
          {steps.map((step) => (
            <article className="step-card" key={step.number}>
              <div className="step-top">
                <span className="step-icon">
                  <Icon name={step.icon} />
                </span>
                <span className="step-number">{step.number}</span>
              </div>
              <h3>{step.title}</h3>
              <p>{step.text}</p>
            </article>
          ))}
        </div>
      </section>
      <div className="topic-strip">
        <span className="topic-icon">
          <Icon name="leaf" />
        </span>
        <div>
          <span className="eyebrow">Available topic</span>
          <h3>Photosynthesis</h3>
        </div>
        <Link href="/topics" className="text-link">
          Explore topic <Icon name="arrow" />
        </Link>
      </div>
    </div>
  );
}
