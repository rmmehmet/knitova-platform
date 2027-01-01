"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";

import sample from "@/content/sample-motif.json";
import { cn } from "@/lib/cn";

const COLORWAYS = [
  { name: "navy", colors: ["#F4F1EA", "#1B2A49", "#B3202A"] },
  { name: "forest", colors: ["#E7E3D4", "#1F4A3C", "#D08B2C"] },
  { name: "slate", colors: ["#2B3A4F", "#DCE4EC", "#3FA37A"] },
] as const;

// Cells keep the real proportions: 20 stitches and 28 rows per 10 cm.
const [WIDTH, HEIGHT] = [14, 10];
const REPEAT = sample.rows[0].length;
const ROWS = sample.rows.length;

const stitch = (x: number, y: number) => {
  const middle = x + WIDTH / 2;
  const [top, bottom, drop] = [y - 3, y + HEIGHT - 2.4, 5];
  return (
    `M${x + 0.7} ${top}L${middle - 0.5} ${top + drop}V${bottom + drop - 2}L${x + 0.7} ${bottom - 2}Z` +
    `M${x + WIDTH - 0.7} ${top}L${middle + 0.5} ${top + drop}V${bottom + drop - 2}L${x + WIDTH - 0.7} ${bottom - 2}Z`
  );
};

/** One calculated motif, first as the grid a technician reads, then as stitches. */
export function KnitChart() {
  const t = useTranslations("chart");
  const [colorway, setColorway] = useState(0);
  const { colors } = COLORWAYS[colorway];
  const cells = sample.rows.flatMap((row, y) =>
    [...row].map((color, x) => ({ x, y, color: Number(color) })),
  );
  const knitted = colors.map((_, index) =>
    cells
      .filter(({ color }) => color === index)
      .map(({ x, y }) => stitch((REPEAT + x) * WIDTH, y * HEIGHT))
      .join(""),
  );
  const grid = [
    ...Array.from({ length: REPEAT + 1 }, (_, x) => `M${x * WIDTH} 0V${ROWS * HEIGHT}`),
    ...Array.from({ length: ROWS + 1 }, (_, y) => `M0 ${y * HEIGHT}H${REPEAT * WIDTH}`),
  ].join("");

  return (
    <figure>
      <svg
        viewBox={`0 0 ${2 * REPEAT * WIDTH} ${ROWS * HEIGHT}`}
        role="img"
        aria-label={t("label")}
        className="w-full rounded-md"
      >
        <rect width="100%" height="100%" fill={colors[0]} />
        <g id="knit-chart-cells">
          {cells
            .filter(({ color }) => color > 0)
            .map(({ x, y, color }) => (
              <rect
                key={`${x}-${y}`}
                x={x * WIDTH}
                y={y * HEIGHT}
                width={WIDTH}
                height={HEIGHT}
                fill={colors[color]}
              />
            ))}
        </g>
        <path d={grid} stroke="#7d8896" strokeOpacity="0.45" strokeWidth="0.6" />
        {/* The gaps between stitches show a darker shade of the same yarn. */}
        <use href="#knit-chart-cells" x={REPEAT * WIDTH} />
        <rect
          x={REPEAT * WIDTH}
          width={REPEAT * WIDTH}
          height={ROWS * HEIGHT}
          fill="#0a1424"
          fillOpacity="0.38"
        />
        {knitted.map((path, index) => (
          <path key={index} d={path} fill={colors[index]} />
        ))}
      </svg>
      <figcaption className="mt-4 flex flex-wrap items-center justify-between gap-4 text-sm text-on-navy-muted">
        <span className="max-w-[46ch]">{t("caption")}</span>
        <span role="group" aria-label={t("colors")} className="flex gap-2">
          {COLORWAYS.map(({ name, colors: swatch }, index) => (
            <button
              key={name}
              type="button"
              aria-label={t(name)}
              aria-pressed={index === colorway}
              onClick={() => setColorway(index)}
              className={cn(
                "flex h-8 overflow-hidden rounded border-2 border-transparent",
                index === colorway && "border-on-navy",
              )}
            >
              {swatch.map((color) => (
                <span key={color} className="w-4" style={{ background: color }} />
              ))}
            </button>
          ))}
        </span>
      </figcaption>
    </figure>
  );
}
