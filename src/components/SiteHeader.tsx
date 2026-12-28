"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { Icon } from "./Icon";
import { PreferencesInitializer } from "./Preferences";

export function SiteHeader() {
  const pathname = usePathname();
  const [openAtPath, setOpenAtPath] = useState<string | null>(null);
  const open = openAtPath === pathname;
  return (
    <>
      <PreferencesInitializer />
      <a className="skip-link" href="#main-content">
        Skip to content
      </a>
      <header className="site-header">
        <div className="header-inner">
          <Link className="wordmark" href="/" aria-label="TeachBack home">
            <span className="brand-mark">
              <Icon name="leaf" />
            </span>
            TeachBack
          </Link>
          <button
            type="button"
            className="menu-toggle icon-button"
            aria-label="Menu"
            aria-expanded={open}
            aria-controls="site-nav"
            onClick={() => setOpenAtPath(open ? null : pathname)}
          >
            <Icon name={open ? "close" : "menu"} />
          </button>
          <nav
            id="site-nav"
            className={`site-nav ${open ? "open" : ""}`}
            aria-label="Main navigation"
            onKeyDown={(e) => {
              if (e.key === "Escape") setOpenAtPath(null);
            }}
          >
            {[
              ["/", "Home"],
              ["/sessions", "My sessions"],
              ["/settings/accessibility", "Settings"],
            ].map(([href, title]) => (
              <Link
                key={href}
                href={href}
                aria-current={pathname === href ? "page" : undefined}
                onClick={() => setOpenAtPath(null)}
              >
                {title}
              </Link>
            ))}
          </nav>
        </div>
      </header>
    </>
  );
}
