"use client";
import { photosynthesis } from "@/data/photosynthesis";
import type { Evidence } from "@/lib/contracts";

const positions = [
  [220, 130],
  [135, 65],
  [93, 116],
  [303, 65],
  [88, 173],
  [151, 207],
  [300, 185],
  [353, 133],
  [210, 65],
  [352, 80],
  [249, 206],
];
const coords = Object.fromEntries(photosynthesis.concepts.map((c, i) => [c.id, positions[i]]));
export function BrainDiagram({ current }: { current: Record<string, Evidence> }) {
  return (
    <svg className="brain-diagram" viewBox="0 0 440 270" aria-hidden="true">
      <path
        className="brain-outline"
        d="M220 34c-20-22-57-24-78-8-28-7-50 10-58 30-25 4-41 27-37 51-17 20-12 49 5 63 1 25 21 43 46 45 17 24 44 27 70 17 17 9 37 6 52-7 21 13 42 15 61 5 26 7 51-2 64-21 27-3 44-24 43-47 19-17 21-42 6-61 2-25-12-45-36-51-13-23-34-34-58-29-24-16-58-13-80 13Z"
      />
      <path
        className="brain-fold"
        d="M220 35v189M143 27c-17 24-13 45-3 59m-53-29c18 0 30 8 35 21M48 107c22-7 42 1 49 16m-43 46c15-15 35-17 53-9m-5 54c7-23 22-35 42-41m20 57c-10-15-10-32-3-46m137-157c14 22 11 40 2 56m56-32c-18 1-28 10-34 23m73 28c-24-6-39 1-48 16m39 46c-18-15-34-16-51-9m11 52c-9-20-23-34-40-39m-22 55c11-16 12-34 5-47"
      />
      {photosynthesis.edges.map((edge) => {
        const a = coords[edge.from],
          b = coords[edge.to];
        return (
          <line
            key={edge.id}
            x1={a[0]}
            y1={a[1]}
            x2={b[0]}
            y2={b[1]}
            className={`brain-edge ${current[edge.id]?.state || "unexplored"}`}
          />
        );
      })}
      {photosynthesis.concepts.map((c) => (
        <circle
          key={c.id}
          cx={coords[c.id][0]}
          cy={coords[c.id][1]}
          r={current[c.id]?.state === "demonstrated" ? 8 : 5}
          className={`brain-node ${current[c.id]?.state || "unexplored"}`}
        />
      ))}
    </svg>
  );
}

export function TreeDiagram() {
  return (
    <div className="tree-illustration" aria-hidden="true">
      <svg viewBox="0 0 320 160">
        <path
          d="M160 146V53m0 65-49-38m49 25 50-40m-50 17-31-41m31 107 42 10m-42-10-38 10"
          fill="none"
          stroke="currentColor"
          strokeWidth="5"
          strokeLinecap="round"
        />
        {[
          [108, 73],
          [132, 39],
          [159, 46],
          [209, 61],
          [224, 90],
          [92, 97],
          [176, 27],
          [195, 92],
        ].map(([x, y], i) => (
          <ellipse key={i} cx={x} cy={y} rx="19" ry="12" transform={`rotate(-25 ${x} ${y})`} />
        ))}
      </svg>
    </div>
  );
}
