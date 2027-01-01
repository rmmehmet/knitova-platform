"use client";

import { useQuery } from "@tanstack/react-query";
import { PencilLine } from "lucide-react";
import { useFormatter, useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Field, Textarea } from "@/components/ui/field";
import { api, useErrorText } from "@/features/session/api";

import { isSafeFromPhoto } from "./photo-reading";
import {
  applied,
  blockedBy,
  type Proposal,
  PROPOSAL_FIELDS,
  type ProposalField,
} from "./proposal";
import type { BeanieSettings } from "./types";

const MAX_DESCRIPTION = 2000; // The limit of the API.

type Props = {
  companyId: string;
  settings: BeanieSettings;
  onApply: (settings: BeanieSettings) => void;
};

/** Describe a beanie in words, then choose which of the values that were read to use. */
export function Describe({ companyId, settings, onApply }: Props) {
  const t = useTranslations("describe");
  const [open, setOpen] = useState(false);
  // The text stays while the page is open, so that it can be corrected and read again.
  const [description, setDescription] = useState("");
  return (
    <div className="border-b border-line p-4">
      <Button className="w-full" onClick={() => setOpen(true)}>
        <PencilLine aria-hidden /> {t("open")}
      </Button>
      {open && (
        <Dialog open onOpenChange={setOpen} title={t("title")} description={t("text")} wide>
          <DescribeForm
            companyId={companyId}
            settings={settings}
            description={description}
            onDescription={setDescription}
            onApply={(next) => {
              onApply(next);
              setOpen(false);
            }}
          />
        </Dialog>
      )}
    </div>
  );
}

type FormProps = Props & { description: string; onDescription: (text: string) => void };

function DescribeForm({ companyId, settings, description, onDescription, onApply }: FormProps) {
  const t = useTranslations("describe");
  const errorText = useErrorText();
  const address = `/companies/${companyId}/proposals`;
  const [empty, setEmpty] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const [proposal, setProposal] = useState<Proposal>();
  const reading = useRef<AbortController>(undefined);
  useEffect(() => () => reading.current?.abort(), []);

  const { data: availability, error: unreachable } = useQuery({
    queryKey: ["proposals", companyId],
    queryFn: () => api<{ provider: "claude" | "local" | null }>("GET", address),
    retry: false,
  });

  const read = async () => {
    if (!description.trim()) {
      setEmpty(true);
      return;
    }
    const current = new AbortController();
    reading.current = current;
    setBusy(true);
    setError(undefined);
    setProposal(undefined);
    try {
      const body = { description, layers: settings.layers };
      setProposal(await api<Proposal>("POST", address, body, current.signal));
    } catch (problem) {
      if (current.signal.aborted) return; // The dialog was closed.
      setError(errorText(problem));
    }
    setBusy(false);
  };

  return (
    <div className="grid gap-4">
      <form
        noValidate
        className="grid gap-3"
        onSubmit={(event) => {
          event.preventDefault();
          void read();
        }}
      >
        <Field
          label={t("description")}
          hint={availability?.provider ? t(`privacy.${availability.provider}`) : undefined}
          error={empty && !description.trim() ? t("descriptionNeeded") : undefined}
        >
          {(attributes) => (
            <Textarea
              {...attributes}
              maxLength={MAX_DESCRIPTION}
              placeholder={t("example")}
              value={description}
              onChange={(event) => {
                onDescription(event.target.value);
                // Values of an older text must not look like values of this one.
                setProposal(undefined);
              }}
              readOnly={busy}
            />
          )}
        </Field>
        {availability?.provider && (
          <div className="flex justify-end">
            <Button type="submit" variant={proposal ? "secondary" : "primary"} disabled={busy}>
              {busy ? t("reading") : t("read")}
            </Button>
          </div>
        )}
      </form>
      {availability?.provider === null && (
        <div role="status" className="rounded-lg bg-warn-wash px-4 py-3 text-sm text-warn-ink">
          <p className="font-semibold">{t("notConfiguredTitle")}</p>
          <p className="mt-1">{t("notConfiguredText")}</p>
        </div>
      )}
      {(error || unreachable) && (
        <p role="alert" className="rounded-lg bg-danger-wash px-4 py-3 text-sm text-danger-ink">
          {error ?? errorText(unreachable)}
        </p>
      )}
      <div aria-live="polite">
        {proposal && <Values proposal={proposal} settings={settings} onApply={onApply} />}
      </div>
    </div>
  );
}

type ValuesProps = {
  source?: "text" | "photo";
  proposal: Proposal;
  settings: BeanieSettings;
  onApply: (settings: BeanieSettings) => void;
};

/** Proposed values beside the current ones. Only those that the user accepts are used. */
export function Values({ source = "text", proposal, settings, onApply }: ValuesProps) {
  const t = useTranslations("describe");
  const show = useShownValue();
  const proposed = PROPOSAL_FIELDS.filter((field) => proposal[field]);
  const [accepted, setAccepted] = useState<ReadonlySet<ProposalField>>(
    () =>
      new Set(
        proposed.filter((field) => source === "text" || isSafeFromPhoto(field, proposal)),
      ),
  );
  const usable = proposed.filter(
    (field) => accepted.has(field) && !blockedBy(field, proposal, accepted, settings),
  );
  const names = (fields: ProposalField[]) =>
    fields.map((field) => t(`field.${field}`)).join(", ");

  const toggle = (field: ProposalField) => {
    const next = new Set(accepted);
    if (!next.delete(field)) next.add(field);
    setAccepted(next);
  };

  return (
    <div className="grid gap-4 text-sm">
      {proposed.length === 0 ? (
        <p className="text-ink-muted">{t("nothing")}</p>
      ) : (
        <div>
          <h3 className="font-semibold">{t("values")}</h3>
          <p className="text-ink-muted">{t(source === "photo" ? "photoText" : "valuesText")}</p>
          <ul className="mt-2 divide-y divide-line border-y border-line">
            {proposed.map((field) => {
              const blocked = blockedBy(field, proposal, accepted, settings);
              const size =
                field === "width_mm" || field === "height_mm" ? proposal[field] : undefined;
              return (
                <li key={field}>
                  <label className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-3 gap-y-1 py-2.5 sm:grid-cols-[auto_minmax(0,1fr)_minmax(0,1fr)]">
                    <input
                      type="checkbox"
                      className="mt-0.5 size-4 accent-brand"
                      checked={accepted.has(field) && !blocked}
                      disabled={Boolean(blocked)}
                      onChange={() => toggle(field)}
                    />
                    <span className="min-w-0 break-words">
                      <span className="block font-medium">{t(`field.${field}`)}</span>
                      <span className="text-ink-muted">
                        {source === "text"
                          ? `“${proposal[field]!.quote}”`
                          : t(field === "width_mm" ? "byYou" : "byPhoto")}
                      </span>
                    </span>
                    <span className="min-w-0 break-words max-sm:col-start-2">
                      <span className="block font-medium tabular-nums">
                        {field === "color" && (
                          <span
                            aria-hidden
                            className="mr-2 inline-block size-3.5 rounded-sm border border-line align-[-2px]"
                            style={{ background: proposal.color?.display_hex }}
                          />
                        )}
                        {show.proposed(field, proposal)}
                      </span>
                      <span className="block text-ink-muted tabular-nums">
                        {t("now", { value: show.current(field, settings) })}
                      </span>
                      {size?.measured_on === "finished" && (
                        <span className="block text-xs text-ink-muted">
                          {field === "width_mm"
                            ? t("fromWidth")
                            : t("fromHeight", { layers: size.layers ?? 1 })}
                        </span>
                      )}
                      {source === "photo" && field === "gauge" && (
                        <span className="block text-xs text-ink-muted">{t("visibleOnly")}</span>
                      )}
                      {blocked && (
                        <span className="block text-xs text-warn-ink">{t(`blocked.${blocked}`)}</span>
                      )}
                    </span>
                  </label>
                </li>
              );
            })}
          </ul>
        </div>
      )}
      {proposal.unclear.length > 0 && (
        <p className="text-warn-ink">{t("unclear", { fields: names(proposal.unclear) })}</p>
      )}
      {proposal.missing.length > 0 && (
        <p className="text-ink-muted">{t("missing", { fields: names(proposal.missing) })}</p>
      )}
      {proposal.other_wishes.length > 0 && (
        <p className="break-words text-ink-muted">
          {t("otherWishes", { words: proposal.other_wishes.map((words) => `“${words}”`).join(", ") })}
        </p>
      )}
      {proposed.length > 0 && (
        <div className="flex justify-end">
          <Button
            variant="primary"
            disabled={usable.length === 0}
            onClick={() => {
              onApply(applied(proposal, accepted, settings));
              toast(t("applied", { count: usable.length }));
            }}
          >
            {t("apply", { count: usable.length })}
          </Button>
        </div>
      )}
    </div>
  );
}

/** Settings in the words of the form. */
function useShownValue() {
  const t = useTranslations("studio.form");
  const own = useTranslations("describe");
  const format = useFormatter();
  const length = (value: number) => `${format.number(value, { maximumFractionDigits: 1 })} mm`;

  const shown = (field: ProposalField, settings: BeanieSettings): string => {
    const { body, colors } = settings;
    switch (field) {
      case "layers":
        return t(settings.layers === 2 ? "two" : "one");
      case "construction":
        return t(settings.construction === "seamless" ? "seamless" : "flat");
      case "width_mm":
        return length(settings.width_mm);
      case "height_mm":
        return length(body.height_mm);
      case "turn_up_mm":
        return length(settings.turn_up_mm ?? 0);
      case "structure":
        return body.structure.kind === "rib"
          ? `${t("rib")} ${body.structure.knit}×${body.structure.purl}`
          : t(body.structure.kind);
      case "color":
        return settings.motif ? t("motif") : (colors?.[0]?.name ?? t("unstated"));
      case "gauge":
        return own("gauge", {
          stitches: body.gauge.wales_per_10cm,
          rows: body.gauge.courses_per_10cm,
        });
    }
  };

  return {
    current: shown,
    /** A proposal is shown like settings that hold only its own values. */
    proposed: (field: ProposalField, proposal: Proposal) =>
      shown(field, {
        title: "",
        construction: proposal.construction?.value ?? "flat_seamed",
        layers: proposal.layers?.value ?? 1,
        width_mm: proposal.width_mm?.value ?? 0,
        turn_up_mm: proposal.turn_up_mm?.value,
        colors: proposal.color ? [proposal.color] : undefined,
        body: {
          height_mm: proposal.height_mm?.value ?? 0,
          structure: proposal.structure?.value ?? { kind: "plain" },
          gauge: proposal.gauge?.value ?? {
            wales_per_10cm: 0,
            courses_per_10cm: 0,
            source: "estimated",
          },
        },
      }),
  };
}
