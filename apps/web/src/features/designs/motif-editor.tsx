"use client";

import { Hand, Maximize, PaintBucket, Pencil, Redo2, Undo2, ZoomIn, ZoomOut } from "lucide-react";
import { useTranslations } from "next-intl";
import {
  type KeyboardEvent,
  type PointerEvent,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
} from "react";

import { Button } from "@/components/ui/button";
import { ConfirmDialog, Dialog } from "@/components/ui/dialog";
import { cn } from "@/lib/cn";

import type { DesignPreview, MotifView } from "./engine";
import {
  type Cell,
  change,
  endStroke,
  fill,
  paint,
  redo,
  type Rows,
  startHistory,
  undo,
} from "./motif-grid";
import type { MotifGrid } from "./types";

const ZOOMS = [1, 1.5, 2, 3, 4, 6, 8, 12, 16];
const MIN_LINES_PX = 6; // Lines between smaller stitches would hide the motif.
const TOOLS = { paint: Pencil, fill: PaintBucket, move: Hand };
const ARROWS: Record<string, [row: number, stitch: number]> = {
  ArrowUp: [1, 0],
  ArrowDown: [-1, 0],
  ArrowLeft: [0, -1],
  ArrowRight: [0, 1],
};

type Tool = keyof typeof TOOLS;
type EditorProps = {
  motif: MotifView;
  /** The yarns as they are shown; the same order as the colours of the motif. */
  yarns: DesignPreview["colors"];
  onApply: (grid: MotifGrid) => void;
  onClose: () => void;
};

/** Correct one motif. Nothing changes in the design until the corrections are applied. */
export function MotifEditor({ motif, yarns, onApply, onClose }: EditorProps) {
  const t = useTranslations("motifEditor");
  const [history, setHistory] = useState(() => startHistory(motif.rows));
  const [tool, setTool] = useState<Tool>("paint");
  const [color, setColor] = useState(Math.min(1, motif.colors.length - 1));
  const [cursor, setCursor] = useState<Cell | null>(null);
  const [leaving, setLeaving] = useState(false);

  const { rows } = history;
  const changed = rows.some((row, index) => row !== motif.rows[index]);

  const draw = (from: Cell, to: Cell) =>
    setHistory((old) =>
      change(old, tool === "fill" ? fill(old.rows, to, color) : paint(old.rows, from, to, color)),
    );

  const shortcut = (event: KeyboardEvent) => {
    if (!event.ctrlKey && !event.metaKey) return;
    const key = event.key.toLowerCase();
    if (key !== "z" && key !== "y") return;
    event.preventDefault();
    setHistory(key === "y" || event.shiftKey ? redo : undo);
  };

  return (
    <Dialog
      open
      onOpenChange={(open) => {
        if (open) return;
        if (changed) setLeaving(true);
        else onClose();
      }}
      title={t("title")}
      description={t("text")}
      wide
    >
      <div className="grid grid-cols-[minmax(0,1fr)] gap-3" onKeyDown={shortcut}>
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
          <div role="group" aria-label={t("tools")} className="flex flex-wrap gap-1">
            {(Object.keys(TOOLS) as Tool[]).map((name) => {
              const Icon = TOOLS[name];
              return (
                <Button
                  key={name}
                  aria-pressed={tool === name}
                  className={cn(tool === name && "border-brand bg-brand-wash text-brand-ink")}
                  onClick={() => setTool(name)}
                >
                  <Icon aria-hidden /> {t(name)}
                </Button>
              );
            })}
          </div>
          <div className="flex gap-1">
            <Button
              size="icon"
              aria-label={t("undo")}
              disabled={history.past.length === 0}
              onClick={() => setHistory(undo)}
            >
              <Undo2 aria-hidden />
            </Button>
            <Button
              size="icon"
              aria-label={t("redo")}
              disabled={history.future.length === 0}
              onClick={() => setHistory(redo)}
            >
              <Redo2 aria-hidden />
            </Button>
          </div>
        </div>

        <div role="group" aria-label={t("colors")} className="flex flex-wrap gap-1">
          {yarns.map(({ name, display_hex }, index) => (
            <Button
              key={index}
              aria-pressed={color === index}
              aria-label={t("color", { number: index + 1, name })}
              className={cn("px-2", color === index && "border-brand bg-brand-wash text-brand-ink")}
              onClick={() => {
                setColor(index);
                if (tool === "move") setTool("paint");
              }}
            >
              <span
                aria-hidden
                className="size-5 rounded border border-line-strong"
                style={{ background: display_hex }}
              />
              {index + 1}
            </Button>
          ))}
        </div>

        <Stitches
          motif={motif}
          yarns={yarns}
          rows={rows}
          tool={tool}
          cursor={cursor}
          onPoint={setCursor}
          onDraw={draw}
          onDrawEnd={() => setHistory(endStroke)}
        />

        <div className="flex flex-wrap items-center gap-2">
          <p className="mr-auto text-sm text-ink-muted tabular-nums">
            {cursor
              ? t("position", {
                  row: cursor.row + 1,
                  stitch: cursor.stitch + 1,
                  color: parseInt(rows[cursor.row][cursor.stitch], 16) + 1,
                })
              : t("hint")}
          </p>
          <Button onClick={() => (changed ? setLeaving(true) : onClose())}>{t("cancel")}</Button>
          <Button
            variant="primary"
            disabled={!changed}
            onClick={() => onApply({ colors: motif.colors, rows: [...rows] })}
          >
            {t("apply")}
          </Button>
        </div>
      </div>

      <ConfirmDialog
        open={leaving}
        onOpenChange={setLeaving}
        title={t("leaveTitle")}
        description={t("leaveText")}
        confirmLabel={t("leave")}
        onConfirm={onClose}
      />
    </Dialog>
  );
}

type StitchesProps = {
  motif: MotifView;
  yarns: DesignPreview["colors"];
  rows: Rows;
  tool: Tool;
  cursor: Cell | null;
  onPoint: (cell: Cell | null) => void;
  onDraw: (from: Cell, to: Cell) => void;
  onDrawEnd: () => void;
};

/** The motif to scale, last knitted row on top. Only the visible part is drawn. */
function Stitches(props: StitchesProps) {
  const { motif, yarns, rows, tool, cursor, onPoint, onDraw, onDrawEnd } = props;
  const t = useTranslations("motifEditor");
  const frame = useRef<HTMLDivElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const last = useRef<Cell | null>(null);
  const shownWidth = useRef(0);
  const [view, setView] = useState({ width: 0, height: 0 });
  const [scroll, setScroll] = useState({ left: 0, top: 0 });
  const [step, setStep] = useState(0);

  const stitches = rows[0].length;
  const fit = Math.min(view.width / motif.width_mm, view.height / motif.height_mm);
  const width = motif.width_mm * fit * ZOOMS[step];
  const height = motif.height_mm * fit * ZOOMS[step];
  const stitchPx = width / stitches;
  const rowPx = height / rows.length;
  const left = Math.max(0, (view.width - width) / 2);
  const top = Math.max(0, (view.height - height) / 2);

  const picture = useMemo(() => pictureOf(rows, yarns), [rows, yarns]);

  useEffect(() => {
    const element = frame.current!;
    const observer = new ResizeObserver(() =>
      setView({ width: element.clientWidth, height: element.clientHeight }),
    );
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  // Keep the middle of the view in place while zooming.
  useLayoutEffect(() => {
    const element = frame.current!;
    if (shownWidth.current > 0 && width > 0) {
      const ratio = width / shownWidth.current;
      element.scrollLeft = (element.scrollLeft + element.clientWidth / 2) * ratio - element.clientWidth / 2;
      element.scrollTop = (element.scrollTop + element.clientHeight / 2) * ratio - element.clientHeight / 2;
    }
    shownWidth.current = width;
  }, [width]);

  useLayoutEffect(() => {
    const context = canvas.current!.getContext("2d")!;
    const ratio = window.devicePixelRatio;
    canvas.current!.width = Math.round(view.width * ratio);
    canvas.current!.height = Math.round(view.height * ratio);
    if (!(width > 0)) return;
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
    context.translate(left - scroll.left, top - scroll.top);
    context.imageSmoothingEnabled = false;
    context.drawImage(picture, 0, 0, width, height);

    if (stitchPx >= MIN_LINES_PX && rowPx >= MIN_LINES_PX / 2) {
      context.beginPath();
      const firstStitch = Math.floor(scroll.left / stitchPx);
      const lastStitch = Math.min(stitches, Math.ceil((scroll.left + view.width) / stitchPx));
      for (let stitch = firstStitch; stitch <= lastStitch; stitch++) {
        context.moveTo(stitch * stitchPx, 0);
        context.lineTo(stitch * stitchPx, height);
      }
      const firstRow = Math.floor(scroll.top / rowPx);
      const lastRow = Math.min(rows.length, Math.ceil((scroll.top + view.height) / rowPx));
      for (let row = firstRow; row <= lastRow; row++) {
        context.moveTo(0, row * rowPx);
        context.lineTo(width, row * rowPx);
      }
      context.strokeStyle = "rgb(128 128 128 / 0.55)";
      context.lineWidth = 1;
      context.stroke();
    }

    if (cursor) {
      const x = cursor.stitch * stitchPx;
      const y = (rows.length - 1 - cursor.row) * rowPx;
      // Two outlines, so that one is visible on every yarn colour.
      context.lineWidth = 4;
      context.strokeStyle = "#000000";
      context.strokeRect(x, y, stitchPx, rowPx);
      context.lineWidth = 2;
      context.strokeStyle = "#ffffff";
      context.strokeRect(x, y, stitchPx, rowPx);
    }
  }, [picture, view, scroll, cursor, width, height, left, top, stitchPx, rowPx, rows, stitches]);

  const cellAt = (event: PointerEvent) => {
    const box = canvas.current!.getBoundingClientRect();
    const element = frame.current!;
    const x = event.clientX - box.left + element.scrollLeft - left;
    const y = event.clientY - box.top + element.scrollTop - top;
    return { row: rows.length - 1 - Math.floor(y / rowPx), stitch: Math.floor(x / stitchPx) };
  };
  const inside = ({ row, stitch }: Cell) =>
    row >= 0 && row < rows.length && stitch >= 0 && stitch < stitches;

  const press = (event: PointerEvent<HTMLCanvasElement>) => {
    if (event.button !== 0 || !event.isPrimary) return;
    const cell = cellAt(event);
    if (tool === "move") {
      // A finger already scrolls by itself.
      if (event.pointerType === "mouse") event.currentTarget.setPointerCapture(event.pointerId);
      return;
    }
    if (!inside(cell)) return;
    event.currentTarget.setPointerCapture(event.pointerId);
    onPoint(cell);
    onDraw(cell, cell);
    if (tool === "paint") last.current = cell;
    else onDrawEnd();
  };

  const move = (event: PointerEvent<HTMLCanvasElement>) => {
    if (!event.isPrimary) return;
    if (tool === "move" && event.currentTarget.hasPointerCapture(event.pointerId)) {
      frame.current!.scrollBy(-event.movementX, -event.movementY);
      return;
    }
    const cell = cellAt(event);
    onPoint(inside(cell) ? cell : null);
    if (!last.current) return;
    if (cell.row === last.current.row && cell.stitch === last.current.stitch) return;
    onDraw(last.current, cell);
    last.current = cell;
  };

  const release = () => {
    if (last.current) onDrawEnd();
    last.current = null;
  };

  const pressKey = (event: KeyboardEvent) => {
    const arrow = ARROWS[event.key];
    if (!arrow && event.key !== " " && event.key !== "Enter") return;
    event.preventDefault();
    const at = cursor ?? { row: rows.length - 1, stitch: 0 };
    if (!arrow) {
      onPoint(at);
      if (tool === "move") return;
      onDraw(at, at);
      onDrawEnd();
      return;
    }
    const next = cursor
      ? {
          row: Math.min(Math.max(at.row + arrow[0], 0), rows.length - 1),
          stitch: Math.min(Math.max(at.stitch + arrow[1], 0), stitches - 1),
        }
      : at;
    onPoint(next);
    const element = frame.current!;
    const x = next.stitch * stitchPx;
    const y = (rows.length - 1 - next.row) * rowPx;
    element.scrollTo(
      Math.min(Math.max(element.scrollLeft, x + stitchPx - view.width), x),
      Math.min(Math.max(element.scrollTop, y + rowPx - view.height), y),
    );
  };

  return (
    <div>
      <div className="mb-1 flex items-center gap-1">
        <Button
          variant="ghost"
          size="icon"
          aria-label={t("zoomOut")}
          disabled={step === 0}
          onClick={() => setStep(step - 1)}
        >
          <ZoomOut aria-hidden />
        </Button>
        <span className="w-14 text-center text-sm tabular-nums" aria-live="polite">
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
        <span className="ml-auto text-sm text-ink-muted tabular-nums">
          {t("size", { stitches, rows: rows.length })}
        </span>
      </div>
      <div
        ref={frame}
        className="h-[min(50dvh,32rem)] overflow-auto rounded border border-line bg-sunken"
        onScroll={({ currentTarget }) =>
          setScroll({ left: currentTarget.scrollLeft, top: currentTarget.scrollTop })
        }
      >
        <div
          style={{ width: Math.max(width || 0, view.width), height: Math.max(height || 0, view.height) }}
        >
          <canvas
            ref={canvas}
            tabIndex={0}
            role="application"
            aria-label={t("canvas")}
            className={cn(
              "sticky top-0 left-0 block",
              tool === "move" ? "cursor-grab active:cursor-grabbing" : "touch-none cursor-crosshair",
            )}
            style={{ width: view.width, height: view.height }}
            onPointerDown={press}
            onPointerMove={move}
            onPointerUp={release}
            onPointerCancel={release}
            onPointerLeave={() => !last.current && onPoint(null)}
            onKeyDown={pressKey}
          />
        </div>
      </div>
    </div>
  );
}

/** One pixel for each stitch. */
function pictureOf(rows: Rows, yarns: DesignPreview["colors"]) {
  const picture = document.createElement("canvas");
  picture.width = rows[0].length;
  picture.height = rows.length;
  const context = picture.getContext("2d")!;
  const pixels = context.createImageData(picture.width, picture.height);
  const channels = yarns.map(({ display_hex }) =>
    [1, 3, 5].map((at) => parseInt(display_hex.slice(at, at + 2), 16)),
  );
  let position = 0;
  for (let row = rows.length - 1; row >= 0; row--) {
    for (const character of rows[row]) {
      pixels.data.set(channels[parseInt(character, 16)], position);
      pixels.data[position + 3] = 255;
      position += 4;
    }
  }
  context.putImageData(pixels, 0, 0);
  return picture;
}
