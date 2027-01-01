"use client";

import { Maximize, ZoomIn, ZoomOut } from "lucide-react";
import { useTranslations } from "next-intl";
import { type PointerEvent, useState } from "react";

import { Button } from "@/components/ui/button";

import type { DesignPreview } from "./engine";

const ZOOMS = [1, 1.5, 2, 3, 4, 6, 8];

type Section = DesignPreview["sections"][number];

/** The open fabric to scale, last knitted row on top. */
export function FabricDrawing({ preview }: { preview: DesignPreview }) {
  const t = useTranslations("studio");
  const names = useTranslations("sections");
  const [step, setStep] = useState(0);
  const [pointed, setPointed] = useState<string | null>(null);

  const width = Math.max(...preview.sections.map((section) => section.width_mm));
  const height = preview.sections.reduce((sum, section) => sum + section.height_mm, 0);
  const text = Math.max(width, height) * 0.022;
  const margin = text * 1.2;
  const starts = preview.sections.map((_, index) =>
    preview.sections.slice(0, index).reduce((sum, section) => sum + section.height_mm, 0),
  );

  const point = (event: PointerEvent<SVGImageElement>, section: Section) => {
    const box = event.currentTarget.getBoundingClientRect();
    const across = Math.floor(((event.clientX - box.left) / box.width) * section.stitches);
    const up = Math.floor(((box.bottom - event.clientY) / box.height) * section.rows);
    const clamp = (value: number, count: number) => Math.min(Math.max(value, 0), count - 1) + 1;
    setPointed(
      t("pointed", {
        section: names(section.kind),
        row: clamp(up, section.rows),
        stitch: clamp(across, section.stitches),
      }),
    );
  };

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="flex items-center gap-1 border-b border-line bg-surface px-3 py-1.5">
        <Button
          variant="ghost"
          size="icon"
          aria-label={t("zoomOut")}
          disabled={step === 0}
          onClick={() => setStep(step - 1)}
        >
          <ZoomOut aria-hidden />
        </Button>
        <span className="w-12 text-center text-sm tabular-nums" aria-live="polite">
          {ZOOMS[step] * 100}%
        </span>
        <Button
          variant="ghost"
          size="icon"
          aria-label={t("zoomIn")}
          disabled={step === ZOOMS.length - 1}
          onClick={() => setStep(step + 1)}
        >
          <ZoomIn aria-hidden />
        </Button>
        <Button variant="ghost" size="icon" aria-label={t("zoomFit")} onClick={() => setStep(0)}>
          <Maximize aria-hidden />
        </Button>
        <span className="ml-auto truncate text-xs text-ink-muted tabular-nums">
          {pointed ?? t("pointHint")}
        </span>
      </div>
      <div
        className="min-h-0 flex-1 overflow-auto bg-sunken p-4"
        tabIndex={0}
        role="group"
        aria-label={t("drawing")}
      >
        <svg
          viewBox={`${-width / 2 - margin} ${-margin} ${width + 2 * margin} ${height + 2 * margin}`}
          role="img"
          aria-label={preview.sections
            .map((section) =>
              t("sectionSize", {
                section: names(section.kind),
                stitches: section.stitches,
                rows: section.rows,
              }),
            )
            .join(", ")}
          style={{ width: `${ZOOMS[step] * 100}%`, height: `${ZOOMS[step] * 100}%` }}
          onPointerLeave={() => setPointed(null)}
        >
          {preview.sections.map((section, index) => (
            <image
              key={index}
              href={`data:image/png;base64,${section.png_base64}`}
              x={-section.width_mm / 2}
              y={height - starts[index] - section.height_mm}
              width={section.width_mm}
              height={section.height_mm}
              preserveAspectRatio="none"
              style={{ imageRendering: "pixelated" }}
              onPointerMove={(event) => point(event, section)}
            />
          ))}
          {/* An outline, so that dark yarn stays visible on the dark theme. */}
          {preview.sections.map((section, index) => (
            <rect
              key={index}
              x={-section.width_mm / 2}
              y={height - starts[index] - section.height_mm}
              width={section.width_mm}
              height={section.height_mm}
              fill="none"
              stroke="var(--ink-muted)"
              vectorEffect="non-scaling-stroke"
              pointerEvents="none"
            />
          ))}
          {preview.lines.map(({ kind, height_mm }, index) => {
            const label = t(kind);
            const y = height - height_mm;
            const labelWidth = label.length * text * 0.56 + text;
            return (
              <g key={index} pointerEvents="none">
                <line
                  x1={-width / 2 - margin * 0.8}
                  x2={width / 2 + margin * 0.8}
                  y1={y}
                  y2={y}
                  stroke="var(--mark)"
                  strokeWidth={2}
                  strokeDasharray={kind === "turn_up" ? "7 5" : undefined}
                  vectorEffect="non-scaling-stroke"
                />
                <rect
                  x={width / 2 - labelWidth}
                  y={y - text * 1.8}
                  width={labelWidth}
                  height={text * 1.5}
                  rx={text * 0.2}
                  fill="var(--surface)"
                />
                <text
                  x={width / 2 - labelWidth / 2}
                  y={y - text * 0.72}
                  textAnchor="middle"
                  fontSize={text}
                  fontWeight={500}
                  fill="var(--ink)"
                >
                  {label}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}
