"use client";

import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight, ImagePlus, ScanSearch, Trash2 } from "lucide-react";
import { useTranslations } from "next-intl";
import { type DragEvent, useRef, useState } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { ConfirmDialog, Dialog } from "@/components/ui/dialog";
import { Field, Select } from "@/components/ui/field";
import { api, ApiError, send, useAttempt, useErrorText, useRefresh } from "@/features/session/api";
import { Waiting } from "@/features/workspace/waiting";
import { cn } from "@/lib/cn";

import type { Draft } from "./engine";
import { PhotoReader } from "./photo-reader";

const VIEWS = ["front", "side", "back", "top", "detail"] as const;
type View = (typeof VIEWS)[number];
type Photo = { id: string; view: View; width: number; height: number };

// The API has the same limits and enforces them.
const MAX_PHOTOS = 12;
const MAX_BYTES = 20 * 1024 * 1024;
const TYPES = ["image/png", "image/jpeg"];

type PhotosProps = {
  /** Address of the design in the API. */
  design: string;
  canEdit: boolean;
  draft: Draft;
  onApply: (draft: Draft) => void;
};

/** Product photos. They are only read when the user asks for it. */
export function Photos({ design, canEdit, draft, onApply }: PhotosProps) {
  const t = useTranslations("photos");
  const errorText = useErrorText();
  const attempt = useAttempt();
  const refresh = useRefresh();
  const input = useRef<HTMLInputElement>(null);
  const [progress, setProgress] = useState<{ number: number; count: number } | null>(null);
  const [over, setOver] = useState(false);
  const [opened, setOpened] = useState<string | null>(null);
  const [removing, setRemoving] = useState(false);
  const [reading, setReading] = useState(false);

  const address = `${design}/photos`;
  const query = useQuery({
    queryKey: ["photos", address],
    queryFn: () => api<Photo[]>("GET", address),
    retry: false,
  });
  const photos = query.data;
  const index = photos?.findIndex((photo) => photo.id === opened) ?? -1;
  const photo = photos?.[index];
  const canAdd = canEdit && !progress && photos !== undefined && photos.length < MAX_PHOTOS;

  /** One after another. A file that cannot be used does not stop the others. */
  const add = async (files: File[]) => {
    const used = new Set(photos?.map(({ view }) => view));
    for (const [position, file] of files.entries()) {
      setProgress({ number: position + 1, count: files.length });
      // A first guess in the order people usually take them. It can be changed on the photo.
      const view = VIEWS.find((item) => !used.has(item)) ?? "detail";
      try {
        if (!TYPES.includes(file.type)) throw new ApiError("photo_unusable");
        if (file.size > MAX_BYTES) throw new ApiError("photo_too_large");
        await send("POST", `${address}?view=${view}`, file);
        used.add(view);
      } catch (error) {
        toast.error(t("notAdded", { name: file.name, reason: errorText(error) }));
        const wrongFile =
          error instanceof ApiError && ["photo_unusable", "photo_too_large"].includes(error.code);
        if (!wrongFile) break;
      }
    }
    await refresh();
    setProgress(null);
  };

  const drop = (event: DragEvent) => {
    event.preventDefault();
    setOver(false);
    const files = [...event.dataTransfer.files];
    if (canAdd && files.length > 0) void add(files);
  };

  const changeView = async (id: string, view: string) => {
    await attempt(() => api("PATCH", `${address}/${id}`, { view }));
    await refresh();
  };

  const remove = async (id: string) => {
    if (await attempt(() => api("DELETE", `${address}/${id}`))) setOpened(null);
    await refresh();
  };

  return (
    <section
      className={cn("border-b border-line p-4 text-sm", over && canAdd && "bg-sunken")}
      onDragOver={(event) => {
        // Without this the browser would leave the page and open the file.
        event.preventDefault();
        setOver(true);
      }}
      onDragLeave={() => setOver(false)}
      onDrop={drop}
    >
      <h2 className="font-semibold">{t("title")}</h2>
      <p className="mt-1 text-xs text-ink-muted">{t("notRead")}</p>
      {!photos ? (
        <Waiting query={query} />
      ) : (
        <>
          {photos.length === 0 && !canEdit && <p className="mt-2 text-ink-muted">{t("empty")}</p>}
          {photos.length > 0 && (
            <ul className="mt-3 grid grid-cols-3 gap-2 sm:max-xl:grid-cols-6">
              {photos.map(({ id, view }) => (
                <li key={id}>
                  <button
                    type="button"
                    className="block w-full text-left"
                    onClick={() => setOpened(id)}
                  >
                    {/* Private pictures come from the API, which checks the person each time. */}
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img
                      src={`/api/v1${address}/${id}?size=small`}
                      alt={t("alt", { view: t(`views.${view}`) })}
                      loading="lazy"
                      className="aspect-square w-full rounded border border-line bg-canvas object-cover"
                    />
                    <span aria-hidden className="mt-1 block text-xs text-ink-muted">
                      {t(`views.${view}`)}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
          {canEdit && (
            <div className="mt-3 grid justify-items-start gap-2">
              <Button disabled={!canAdd} onClick={() => input.current?.click()}>
                <ImagePlus aria-hidden /> {t("add")}
              </Button>
              <p className="text-xs text-ink-muted" aria-live="polite">
                {progress
                  ? t("progress", progress)
                  : photos.length < MAX_PHOTOS
                    ? t("hint")
                    : t("full")}
              </p>
              <input
                ref={input}
                type="file"
                multiple
                accept={TYPES.join(",")}
                className="hidden"
                aria-label={t("add")}
                onChange={(event) => {
                  const files = [...(event.target.files ?? [])];
                  event.target.value = "";
                  if (files.length > 0) void add(files);
                }}
              />
            </div>
          )}
        </>
      )}

      <Dialog
        wide
        open={photo !== undefined}
        onOpenChange={() => {
          setOpened(null);
          setReading(false);
        }}
        title={photo ? t(reading ? "read" : `views.${photo.view}`) : ""}
      >
        {photo && reading && (
          <PhotoReader
            address={`${address}/${photo.id}`}
            photo={photo}
            alt={t("alt", { view: t(`views.${photo.view}`) })}
            draft={draft}
            onApply={(next) => {
              onApply(next);
              setOpened(null);
              setReading(false);
            }}
            onClose={() => setReading(false)}
          />
        )}
        {photo && photos && !reading && (
          <div className="grid gap-4">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              key={photo.id}
              src={`/api/v1${address}/${photo.id}`}
              width={photo.width}
              height={photo.height}
              alt={t("alt", { view: t(`views.${photo.view}`) })}
              className="h-[60dvh] w-full rounded bg-canvas object-contain"
            />
            <div className="flex flex-wrap items-end gap-2">
              {photos.length > 1 && (
                <>
                  <Button
                    size="icon"
                    aria-label={t("previous")}
                    onClick={() => setOpened(photos.at(index - 1)!.id)}
                  >
                    <ChevronLeft aria-hidden />
                  </Button>
                  <Button
                    size="icon"
                    aria-label={t("next")}
                    onClick={() => setOpened(photos[(index + 1) % photos.length].id)}
                  >
                    <ChevronRight aria-hidden />
                  </Button>
                </>
              )}
              {canEdit && (
                <>
                  <Field label={t("view")} className="w-36">
                    {(attributes) => (
                      <Select
                        {...attributes}
                        value={photo.view}
                        onChange={(event) => void changeView(photo.id, event.target.value)}
                      >
                        {VIEWS.map((view) => (
                          <option key={view} value={view}>
                            {t(`views.${view}`)}
                          </option>
                        ))}
                      </Select>
                    )}
                  </Field>
                  <Button variant="primary" onClick={() => setReading(true)}>
                    <ScanSearch aria-hidden /> {t("read")}
                  </Button>
                  <Button variant="danger" className="ml-auto" onClick={() => setRemoving(true)}>
                    <Trash2 aria-hidden /> {t("remove")}
                  </Button>
                </>
              )}
            </div>
          </div>
        )}
      </Dialog>
      <ConfirmDialog
        open={removing}
        onOpenChange={setRemoving}
        title={t("removeTitle")}
        description={t("removeText")}
        confirmLabel={t("remove")}
        onConfirm={() => photo && void remove(photo.id)}
      />
    </section>
  );
}
