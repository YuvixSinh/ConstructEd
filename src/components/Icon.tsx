import type { SVGProps } from "react";

const paths = {
  leaf: (
    <>
      <path d="M20 4c-8 0-14 2-15 9-1 5 4 8 8 6 6-2 7-9 7-15Z" />
      <path d="M3 21c3-6 7-10 13-13" />
    </>
  ),
  book: (
    <>
      <path d="M3 5c4-1 7 0 9 2 2-2 5-3 9-2v13c-4-1-7 0-9 2-2-2-5-3-9-2Z" />
      <path d="M12 7v13" />
    </>
  ),
  network: (
    <>
      <circle cx="6" cy="6" r="2.5" />
      <circle cx="18" cy="8" r="2.5" />
      <circle cx="10" cy="18" r="2.5" />
      <path d="m8 7 7.5 1M7 8l2 7.5m3-1 4-4" />
    </>
  ),
  check: <path d="m5 12 4 4L19 6" />,
  clock: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </>
  ),
  mic: (
    <>
      <rect x="9" y="3" width="6" height="12" rx="3" />
      <path d="M6 11a6 6 0 0 0 12 0m-6 6v4m-4 0h8" />
    </>
  ),
  text: (
    <>
      <path d="M4 5h16v12H9l-5 4Z" />
      <path d="M8 9h8m-8 4h5" />
    </>
  ),
  volume: (
    <>
      <path d="M4 9h4l5-4v14l-5-4H4Z" />
      <path d="M16 9c2 2 2 4 0 6m2-9c4 3 4 9 0 12" />
    </>
  ),
  settings: (
    <>
      <path d="M4 7h16M4 17h16" />
      <circle cx="9" cy="7" r="2" />
      <circle cx="15" cy="17" r="2" />
    </>
  ),
  list: <path d="M9 6h11M9 12h11M9 18h11M4 6h1m-1 6h1m-1 6h1" />,
  close: <path d="m6 6 12 12M18 6 6 18" />,
  bulb: <path d="M8 15c0-2-3-3-3-7a7 7 0 0 1 14 0c0 4-3 5-3 7m-8 1h8m-7 3h6m-5 3h4" />,
  play: <path d="m8 5 12 7-12 7Z" />,
  pause: <path d="M8 5v14M16 5v14" />,
  trash: <path d="M4 7h16M9 7V4h6v3m-9 0 1 14h10l1-14M10 10v8m4-8v8" />,
  shield: (
    <>
      <path d="M12 3 4 6v6c0 4 3 7 8 9 5-2 8-5 8-9V6Z" />
      <path d="m8 12 3 3 5-6" />
    </>
  ),
  menu: <path d="M4 6h16M4 12h16M4 18h16" />,
  spark: <path d="m12 2 2.3 7.7L22 12l-7.7 2.3L12 22l-2.3-7.7L2 12l7.7-2.3Z" />,
  arrow: <path d="M4 12h15m-6-6 6 6-6 6" />,
};

export type IconName = keyof typeof paths;

export function Icon({ name, ...props }: SVGProps<SVGSVGElement> & { name: IconName }) {
  return (
    <svg
      viewBox="0 0 24 24"
      width="20"
      height="20"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      {...props}
    >
      {paths[name]}
    </svg>
  );
}
