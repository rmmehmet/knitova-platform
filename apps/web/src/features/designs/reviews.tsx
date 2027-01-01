"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";

import { DateText } from "@/components/app/activity";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Field, Textarea } from "@/components/ui/field";

import type { Design, DesignStatus, Review } from "./types";

const MAX_NOTE = 2000; // The limit of the API.

type StepProps = {
  /** The status that the design gets. */
  status: DesignStatus;
  busy: boolean;
  onClose: () => void;
  onConfirm: (note: string) => void;
};

/** Ask for the note of a review step. Only a return needs one. */
export function StepDialog({ status, busy, onClose, onConfirm }: StepProps) {
  const t = useTranslations("reviews");
  const [note, setNote] = useState("");
  const [missing, setMissing] = useState(false);
  const needed = status === "draft";

  return (
    <Dialog
      open
      onOpenChange={(open) => !open && onClose()}
      title={t(`ask.${status}.title`)}
      description={t(`ask.${status}.text`)}
    >
      <form
        noValidate
        className="grid gap-4"
        onSubmit={(event) => {
          event.preventDefault();
          if (needed && !note.trim()) setMissing(true);
          else onConfirm(note);
        }}
      >
        <Field
          label={t(needed ? "reason" : "note")}
          error={missing && !note.trim() ? t("reasonNeeded") : undefined}
        >
          {(attributes) => (
            <Textarea
              {...attributes}
              required={needed}
              maxLength={MAX_NOTE}
              value={note}
              onChange={(event) => setNote(event.target.value)}
            />
          )}
        </Field>
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>{t("cancel")}</Button>
          <Button type="submit" variant="primary" disabled={busy}>
            {t(`ask.${status}.confirm`)}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}

/** Why the design came back, until it is sent again. */
export function ReturnedNotice({ design }: { design: Design }) {
  const t = useTranslations("reviews");
  const last = design.reviews[0];
  if (design.status !== "draft" || last?.status !== "draft") return null;
  return (
    <section
      aria-label={t("returnedLabel")}
      className="rounded-lg border border-line bg-warn-wash px-4 py-3 text-sm text-warn-ink"
    >
      <p className="font-semibold">
        {t("returned", { author: last.author, number: last.version })}
      </p>
      <p className="mt-1 break-words whitespace-pre-line">{last.note}</p>
    </section>
  );
}

/** All review steps, newest first. */
export function Reviews({ steps }: { steps: Review[] }) {
  const t = useTranslations("reviews");
  return (
    <section className="border-b border-line p-4 text-sm">
      <h2 className="font-semibold">{t("title")}</h2>
      {steps.length === 0 && <p className="mt-1 text-ink-muted">{t("empty")}</p>}
      <ol className="mt-2 grid gap-3">
        {steps.map((step) => (
          <li key={step.at} className="min-w-0">
            <p className="font-medium">{t(`step.${step.status}`, { number: step.version })}</p>
            {step.note && <p className="break-words whitespace-pre-line">{step.note}</p>}
            <p className="text-xs text-ink-muted">
              {step.author}, <DateText value={step.at} time />
            </p>
          </li>
        ))}
      </ol>
    </section>
  );
}
