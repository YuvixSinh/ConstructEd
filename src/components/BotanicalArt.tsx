import { useId } from "react";

export function BotanicalArt({ className = "" }: { className?: string }) {
  const id = useId().replace(/:/g, "");
  const leaf = `leaf-${id}`;
  const fill = `fill-${id}`;
  const placements = [
    [210, 316, -52, 1.05],
    [226, 282, 53, 1.03],
    [231, 253, -47, 0.94],
    [240, 220, 52, 0.9],
    [248, 193, -42, 0.84],
    [256, 160, 48, 0.77],
    [262, 132, -31, 0.68],
    [268, 105, 30, 0.6],
    [273, 80, -8, 0.51],
  ];
  return (
    <svg className={className} viewBox="0 0 440 380" fill="none" aria-hidden="true">
      <defs>
        <linearGradient id={fill} x1="0" y1="0" x2="90" y2="-70" gradientUnits="userSpaceOnUse">
          <stop stopColor="#528c62" />
          <stop offset="1" stopColor="#c5dc82" />
        </linearGradient>
        <g id={leaf}>
          <path
            d="M0 0C18-40 50-57 91-47 74-9 38 11 0 0Z"
            fill={`url(#${fill})`}
            stroke="#d9e9a7"
            strokeWidth="1.4"
          />
          <path
            d="M1 0C25-11 55-30 88-46M16-7l6-21m6 14 8-24m5 16 11-22m3 15 11-17m-51 39 21 1m-7-10 23 0m-8-10 21-1m-7-8 15-2"
            stroke="#e0ecad"
            strokeOpacity=".75"
            strokeWidth="1"
          />
        </g>
      </defs>
      <g stroke="#b5d699" strokeOpacity=".25">
        <circle cx="238" cy="181" r="146" />
        <circle cx="238" cy="181" r="128" />
        <path d="M54 181h365M238 16v331M95 69l278 223M91 294 375 64" strokeDasharray="3 7" />
      </g>
      <path
        d="M195 353c22-68 47-147 78-286"
        stroke="#d9e6a5"
        strokeWidth="5"
        strokeLinecap="round"
      />
      <path d="M194 353c24-70 48-148 79-286" stroke="#73955f" strokeWidth="1.5" />
      {placements.map(([x, y, r, s], index) => (
        <use
          key={index}
          href={`#${leaf}`}
          transform={`translate(${x} ${y}) rotate(${r}) scale(${s} ${s})`}
        />
      ))}
      <g fill="#d8e8a6">
        <circle cx="86" cy="173" r="3" />
        <circle cx="365" cy="106" r="3" />
        <circle cx="334" cy="282" r="3" />
        <circle cx="126" cy="79" r="2" />
      </g>
      <g stroke="#d8e8a6" strokeOpacity=".65" strokeWidth="1">
        <path d="M86 173H55l-10 10M365 106h26l10-10M334 282h37" />
      </g>
    </svg>
  );
}
