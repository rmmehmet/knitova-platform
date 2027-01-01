"use client";

import { useTranslations } from "next-intl";
import { type KeyboardEvent, type PointerEvent, useEffect, useId, useRef, useState } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Field, Input, Select } from "@/components/ui/field";
import { api, useErrorText } from "@/features/session/api";

import { Values } from "./describe";
import type { Draft } from "./engine";
import {
  type BeanieReading,
  colorName,
  fromPhoto,
  isLargeEnough,
  movedRegion,
  type Point,
  type Region,
  regionBetween,
  withMotif,
} from "./photo-reading";

const CROWNS = ["up", "right", "down", "left"] as const;
const MAX_WIDTH_MM = 2000; // The limit of the API.

type ReaderProps = {
  /** Address of the photo in the API. */
  address: string;
  photo: { width: number; height: number };
  alt: string;
  draft: Draft;
  onApply: (draft: Draft) => void;
  onClose: () => void;
};

/** Mark a beanie or a motif on a photo, then choose which of the estimates to use. */
export function PhotoReader({ address, photo, alt, draft, onApply, onClose }: ReaderProps) {
  const t = useTranslations("photoReader");
  const errorText = useErrorText();
  const hint = useId();
  const [what, setWhat] = useState<"beanie" | "motif">("beanie");
  const [crown, setCrown] = useState<(typeof CROWNS)[number]>("up");
  const [width, setWidth] = useState("");
  const [region, setRegion] = useState<Region>({
    left: 0,
    top: 0,
    right: photo.width,
    bottom: photo.height,
  });
  const [start, setStart] = useState<Point>();
  const [busy, setBusy] = useState(false);
  const [asked, setAsked] = useState(false);
  const [error, setError] = useState<string>();
  const [beanie, setBeanie] = useState<{ reading: BeanieReading; widthMm: number }>();
  const [motif, setMotif] = useState<string>();
  const reading = useRef<AbortController>(undefined);
  useEffect(() => () => reading.current?.abort(), []);

  const widthMm = Number(width.replace(",", "."));
  const widthFits = widthMm > 0 && widthMm <= MAX_WIDTH_MM;

  /** An older result must not look like one of the new marking. */
  const reset = () => {
    reading.current?.abort();
    setBusy(false);
    setBeanie(undefined);
    setMotif(undefined);
    setError(undefined);
  };

  const pointAt = (event: PointerEvent<SVGSVGElement>): Point => {
    const box = event.currentTarget.getBoundingClientRect();
    return [
      ((event.clientX - box.left) / box.width) * photo.width,
      ((event.clientY - box.top) / box.height) * photo.height,
    ];
  };
  const press = (event: PointerEvent<SVGSVGElement>) => {
    event.currentTarget.setPointerCapture(event.pointerId);
    setStart(pointAt(event));
  };
  const drag = (event: PointerEvent<SVGSVGElement>) => {
    if (!start) return;
    const next = regionBetween(start, pointAt(event), photo);
    if (!isLargeEnough(next)) return; // A click keeps the marking.
    reset();
    setRegion(next);
  };
  const keys = (event: KeyboardEvent) => {
    const step = Math.max(photo.width, photo.height) / 50;
    const next = movedRegion(region, event.key, event.shiftKey, photo, step);
    if (!next) return;
    event.preventDefault();
    reset();
    setRegion(next);
  };

  const read = async () => {
    setAsked(true);
    if (what === "beanie" && !widthFits) return;
    reset();
    const current = new AbortController();
    reading.current = current;
    setBusy(true);
    const marked = { ...region, crown };
    try {
      if (what === "beanie") {
        const body = { ...marked, width_mm: widthMm };
        const found = await api<BeanieReading>("POST", `${address}/beanie`, body, current.signal);
        setBeanie({ reading: found, widthMm });
      } else {
        const path = `${address}/motif`;
        const cut = await api<{ png_base64: string }>("POST", path, marked, current.signal);
        setMotif(cut.png_base64);
      }
    } catch (problem) {
      if (current.signal.aborted) return;
      setError(errorText(problem));
    }
    setBusy(false);
  };

  const line = Math.max(photo.width, photo.height) / 250;
  const found = beanie?.reading;
  return (
    <div className="grid gap-4">
      <p id={hint} className="text-sm text-ink-muted">
        {t(`mark.${what}`)}
      </p>
      <div
        className="relative mx-auto w-full"
        style={{
          aspectRatio: `${photo.width} / ${photo.height}`,
          maxWidth: `${(50 * photo.width) / photo.height}dvh`,
        }}
      >
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={`/api/v1${address}`} alt={alt} className="size-full rounded" draggable={false} />
        <svg
          viewBox={`0 0 ${photo.width} ${photo.height}`}
          className="absolute inset-0 size-full cursor-crosshair touch-none"
          role="application"
          aria-label={t("region")}
          aria-describedby={hint}
          tabIndex={0}
          onPointerDown={press}
          onPointerMove={drag}
          onPointerUp={() => setStart(undefined)}
          onPointerCancel={() => setStart(undefined)}
          onKeyDown={keys}
        >
          <path
            fillRule="evenodd"
            fill="#0B1526"
            fillOpacity={0.5}
            d={`M0 0H${photo.width}V${photo.height}H0ZM${region.left} ${region.top}V${region.bottom}H${region.right}V${region.top}Z`}
          />
          <rect
            x={region.left}
            y={region.top}
            width={region.right - region.left}
            height={region.bottom - region.top}
            fill="none"
            stroke="#FFFFFF"
            strokeWidth={line}
            strokeDasharray={line * 3}
          />
          {found && (
            <polygon
              points={found.outline.join(" ")}
              fill="none"
              stroke="#E5484D"
              strokeWidth={line}
            />
          )}
          {found?.fold_line && (
            <polyline
              points={found.fold_line.join(" ")}
              fill="none"
              stroke="#FFD60A"
              strokeWidth={line}
            />
          )}
        </svg>
      </div>

      <form
        noValidate
        className="flex flex-wrap items-start gap-3"
        onSubmit={(event) => {
          event.preventDefault();
          void read();
        }}
      >
        <Field label={t("what")} className="w-32">
          {(attributes) => (
            <Select
              {...attributes}
              value={what}
              onChange={(event) => {
                reset();
                setWhat(event.target.value as typeof what);
              }}
            >
              <option value="beanie">{t("beanie")}</option>
              <option value="motif">{t("motif")}</option>
            </Select>
          )}
        </Field>
        <Field label={t("crown")} className="w-32">
          {(attributes) => (
            <Select
              {...attributes}
              value={crown}
              onChange={(event) => {
                reset();
                setCrown(event.target.value as typeof crown);
              }}
            >
              {CROWNS.map((side) => (
                <option key={side} value={side}>
                  {t(`crowns.${side}`)}
                </option>
              ))}
            </Select>
          )}
        </Field>
        {what === "beanie" && (
          <Field
            label={t("width")}
            hint={t("widthHint")}
            error={asked && !widthFits ? t("widthNeeded") : undefined}
            className="w-56"
          >
            {(attributes) => (
              <Input
                {...attributes}
                inputMode="decimal"
                value={width}
                onChange={(event) => {
                  reset();
                  setWidth(event.target.value);
                }}
              />
            )}
          </Field>
        )}
        <div className="ml-auto flex gap-2 sm:pt-6.5">
          <Button onClick={onClose}>{t("back")}</Button>
          <Button type="submit" variant={beanie || motif ? "secondary" : "primary"} disabled={busy}>
            {busy ? t("reading") : t("read")}
          </Button>
        </div>
      </form>

      {error && (
        <p role="alert" className="rounded-lg bg-danger-wash px-4 py-3 text-sm text-danger-ink">
          {error}
        </p>
      )}
      <div aria-live="polite" className="grid gap-3">
        {beanie && (
          <>
            <p className="text-sm">{t("checkLines")}</p>
            {beanie.reading.notes.length > 0 && (
              <ul className="grid gap-1 text-sm text-warn-ink">
                {beanie.reading.notes.map((note) => (
                  <li key={note}>{t(`notes.${note}`)}</li>
                ))}
              </ul>
            )}
            <Values
              source="photo"
              proposal={fromPhoto(
                beanie.reading,
                beanie.widthMm,
                draft.settings.layers,
                t(`colors.${colorName(beanie.reading.color_hex)}`),
              )}
              settings={draft.settings}
              onApply={(settings) => onApply({ ...draft, settings })}
            />
          </>
        )}
        {motif && (
          <div className="flex flex-wrap items-center gap-4">
            {/* A data address needs no image optimisation. */}
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={`data:image/png;base64,${motif}`}
              alt={t("motifAlt")}
              className="max-h-40 max-w-40 rounded border border-line"
            />
            <div className="grid min-w-56 flex-1 justify-items-start gap-2 text-sm">
              <p>{t(draft.settings.motif ? "motifReplaces" : "motifText")}</p>
              <Button
                variant="primary"
                onClick={() => {
                  onApply({ motif, settings: withMotif(draft.settings, t("motifFile")) });
                  toast(t("motifApplied"));
                }}
              >
                {t("useMotif")}
              </Button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
