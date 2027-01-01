"use client";

import { Grid3x3, Upload } from "lucide-react";
import { useLocale, useTranslations } from "next-intl";
import { type ReactNode, useRef, useState } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/dialog";
import { Field, Input, Select } from "@/components/ui/field";
import { useMachines } from "@/features/workspace/data";
import { useCompany } from "@/features/workspace/use-company";
import { Link } from "@/i18n/routing";

import type { DesignPreview, Draft, MotifView } from "./engine";
import { machineLimits, sameMachine } from "./machine";
import { MotifEditor } from "./motif-editor";
import { SAMPLE_MOTIF_IMAGE } from "./sample-motif-image";
import type { BeanieSettings, CrownClosing, MachineLimits, Structure } from "./types";
import { withYarn, yarnAt } from "./yarns";

const MAX_MOTIF_BYTES = 1024 * 1024;
const MAX_YARN_TEXT = 80; // The limit of the pipeline.

type FormProps = {
  draft: Draft;
  onChange: (draft: Draft) => void;
  disabled: boolean;
  /** The calculated motif, once it belongs to this draft. */
  motif?: MotifView;
  /** The last calculation that worked. It may be older than the draft. */
  preview?: DesignPreview;
};

export function SettingsForm({ draft, onChange, disabled, motif: calculated, preview }: FormProps) {
  const t = useTranslations("studio.form");
  const { settings, motif } = draft;
  const { body, cuff } = settings;
  const set = (change: Partial<BeanieSettings>) =>
    onChange({ settings: { ...settings, ...change }, motif });
  const setBody = (change: Partial<BeanieSettings["body"]>) => set({ body: { ...body, ...change } });

  const setColorSource = (source: string) => {
    if (source === "motif") {
      onChange({
        motif: SAMPLE_MOTIF_IMAGE,
        settings: {
          ...settings,
          colors: undefined,
          motif: { image: "example.png", stitches: 25, placement: "repeated", max_colors: 3 },
          body: { ...body, structure: { kind: "jacquard", back: "floats" } },
        },
      });
    } else {
      onChange({
        settings: {
          ...settings,
          motif: undefined,
          colors: [{ name: t("defaultColor"), display_hex: "#1B2A49" }],
          body: { ...body, structure: { kind: "plain" } },
          cuff: cuff && { ...cuff, color: 1 },
          crown: settings.crown?.map((step) => ({ ...step, color: 1 })),
        },
      });
    }
  };

  return (
    <fieldset disabled={disabled} className="divide-y divide-line">
      <legend className="sr-only">{t("legend")}</legend>

      <Group title={t("design")}>
        <Field label={t("name")} className="col-span-2">
          {(attributes) => (
            <Input
              {...attributes}
              value={settings.title}
              onChange={(event) => set({ title: event.target.value })}
            />
          )}
        </Field>
      </Group>

      <Group title={t("size")} text={t("sizeText")}>
        <NumberField label={t("width")} value={settings.width_mm} onChange={(width_mm) => set({ width_mm })} />
        <NumberField
          label={t("height")}
          value={body.height_mm}
          onChange={(height_mm) => setBody({ height_mm })}
        />
        <NumberField
          label={t("turnUp")}
          value={settings.turn_up_mm ?? 0}
          onChange={(turn_up_mm) => set({ turn_up_mm })}
        />
      </Group>

      <Group title={t("making")}>
        <Choice
          label={t("layers")}
          value={String(settings.layers)}
          options={{ "2": t("two"), "1": t("one") }}
          onChange={(value) =>
            // A cuff or shaped crown is not supported with two layers.
            set(value === "2" ? { layers: 2, cuff: undefined, crown: undefined } : { layers: 1 })
          }
        />
        <Choice
          label={t("construction")}
          value={settings.construction}
          options={{ flat_seamed: t("flat"), seamless: t("seamless") }}
          onChange={(construction) =>
            set({
              construction,
              seam_stitches_per_side:
                construction === "seamless" ? 0 : settings.seam_stitches_per_side,
            })
          }
        />
        {settings.construction === "flat_seamed" && (
          <NumberField
            label={t("seam")}
            whole
            value={settings.seam_stitches_per_side ?? 0}
            onChange={(seam_stitches_per_side) => set({ seam_stitches_per_side })}
          />
        )}
        <StructureFields
          structure={body.structure}
          onChange={(structure) => setBody({ structure })}
        />
        <ClosingFields
          closing={settings.crown_closing}
          onChange={(crown_closing) => set({ crown_closing })}
        />
      </Group>

      <GaugeGroup
        title={t("gauge")}
        gauge={body.gauge}
        onChange={(gauge) => setBody({ gauge })}
      />

      <Group title={t("color")}>
        <div className="col-span-2">
          <Choice
            label={t("colorSource")}
            disabled={Boolean(settings.motif?.grid || settings.motif?.yarns)}
            value={settings.motif ? "motif" : "single"}
            options={{ single: t("single"), motif: t("motif") }}
            onChange={setColorSource}
          />
        </div>
        {settings.colors?.[0] && (
          <>
            <Field label={t("yarn")}>
              {(attributes) => (
                <Input
                  {...attributes}
                  value={settings.colors?.[0].name}
                  onChange={(event) =>
                    set({ colors: [{ ...settings.colors![0], name: event.target.value }] })
                  }
                />
              )}
            </Field>
            <Field label={t("screenColor")}>
              {(attributes) => (
                <Input
                  {...attributes}
                  type="color"
                  className="px-1 py-1"
                  value={settings.colors?.[0].display_hex.toLowerCase()}
                  onChange={(event) =>
                    set({
                      colors: [
                        { ...settings.colors![0], display_hex: event.target.value.toUpperCase() },
                      ],
                    })
                  }
                />
              )}
            </Field>
            <Field label={t("yarnCode")} className="col-span-2">
              {(attributes) => (
                <Input
                  {...attributes}
                  maxLength={MAX_YARN_TEXT}
                  value={settings.colors?.[0].yarn_reference ?? ""}
                  onChange={(event) =>
                    set({
                      colors: [
                        {
                          ...settings.colors![0],
                          yarn_reference: event.target.value.trim() ? event.target.value : undefined,
                        },
                      ],
                    })
                  }
                />
              )}
            </Field>
          </>
        )}
        {settings.motif && (
          <MotifFields
            image={motif}
            calculated={calculated}
            palette={preview?.colors ?? []}
            motif={settings.motif}
            onChange={(change, image) =>
              onChange({
                motif: image ?? motif,
                settings: { ...settings, motif: { ...settings.motif!, ...change } },
              })
            }
          />
        )}
      </Group>

      {settings.motif && preview?.motif && (
        <YarnFields
          motif={settings.motif}
          calculated={preview.motif}
          palette={preview.colors}
          onChange={(yarns) => set({ motif: { ...settings.motif!, yarns } })}
        />
      )}

      {settings.layers === 1 && (
        <Group title={t("cuff")}>
          <div className="col-span-2">
            <Choice
              label={t("separateCuff")}
              value={cuff ? "yes" : "no"}
              options={{ no: t("no"), yes: t("yes") }}
              onChange={(value) =>
                set({
                  cuff:
                    value === "yes"
                      ? {
                          height_mm: 60,
                          structure: { kind: "rib", knit: 2, purl: 2 },
                          color: 1,
                          gauge: { ...body.gauge, source: "estimated" },
                        }
                      : undefined,
                })
              }
            />
          </div>
          {cuff && (
            <>
              <NumberField
                label={t("cuffHeight")}
                value={cuff.height_mm}
                onChange={(height_mm) => set({ cuff: { ...cuff, height_mm } })}
              />
              <NumberField
                label={t("colorNumber")}
                whole
                value={cuff.color}
                onChange={(color) => set({ cuff: { ...cuff, color } })}
              />
              <StructureFields
                structure={cuff.structure}
                onChange={(structure) => set({ cuff: { ...cuff, structure } })}
              />
            </>
          )}
        </Group>
      )}
      {cuff && (
        <GaugeGroup
          title={t("cuffGauge")}
          gauge={cuff.gauge}
          onChange={(gauge) => set({ cuff: { ...cuff, gauge } })}
        />
      )}

      <MachineFields
        machine={settings.limits?.machine}
        onChange={(machine) => set({ limits: { ...settings.limits, machine } })}
      />

      <Group title={t("limits")} text={t("limitsText")}>
        <NumberField
          label={t("maxColors")}
          whole
          optional
          value={settings.limits?.max_colors_per_row}
          onChange={(max_colors_per_row) =>
            set({ limits: { ...settings.limits, max_colors_per_row } })
          }
        />
        <NumberField
          label={t("maxFloat")}
          whole
          optional
          value={settings.limits?.max_float_stitches}
          onChange={(max_float_stitches) =>
            set({ limits: { ...settings.limits, max_float_stitches } })
          }
        />
      </Group>
    </fieldset>
  );
}

const Group = ({ title, text, children }: { title: string; text?: string; children: ReactNode }) => (
  <section className="p-4">
    <h2 className="text-sm font-semibold">{title}</h2>
    {text && <p className="mt-0.5 text-xs text-ink-muted">{text}</p>}
    <div className="mt-3 grid grid-cols-2 items-end gap-3">{children}</div>
  </section>
);

type MachineProps = {
  machine?: MachineLimits;
  onChange: (machine: MachineLimits | undefined) => void;
};

/** The machine of this design, copied from the list of the company. */
function MachineFields({ machine, onChange }: MachineProps) {
  const t = useTranslations("studio.form");
  const { company, path } = useCompany();
  const { data: machines, isError } = useMachines(company.id);
  const listed = machine && machines?.find((item) => sameMachine(machine, item));
  const missing =
    machine && !machine.needles && !machine.yarn_carriers
      ? "noNumbers"
      : machine && !machine.needles
        ? "noNeedles"
        : machine && !machine.yarn_carriers
          ? "noCarriers"
          : undefined;

  return (
    <Group title={t("machine")} text={t("machineText")}>
      <div className="col-span-2 grid gap-2 text-xs text-ink-muted">
        <Choice
          label={t("machineChoice")}
          value={listed?.id ?? (machine ? "kept" : "none")}
          options={{
            none: t("unstated"),
            ...(machine && !listed && { kept: machines ? t("machineKept", { name: machine.name }) : machine.name }),
            ...Object.fromEntries((machines ?? []).map(({ id, name }) => [id, name])),
          }}
          onChange={(id) => {
            const chosen = machines?.find((item) => item.id === id);
            if (chosen) onChange(machineLimits(chosen));
            else if (id === "none") onChange(undefined);
          }}
        />
        {isError && <p className="text-danger-ink">{t("machinesFailed")}</p>}
        {machine && machines && !listed && <p className="text-warn-ink">{t("machineChanged")}</p>}
        {machine && (
          <p>
            {t("machineNumbers", {
              gauge: machine.gauge || "–",
              needles: machine.needles ?? "–",
              carriers: machine.yarn_carriers ?? "–",
            })}
          </p>
        )}
        {missing && <p className="text-warn-ink">{t(missing)}</p>}
        {(missing || machines?.length === 0) && (
          <Link href={`${path}/machines`} className="text-ink underline">
            {t("openMachines")}
          </Link>
        )}
      </div>
    </Group>
  );
}

type ChoiceProps<Value extends string> = {
  label: string;
  disabled?: boolean;
  value: Value;
  options: Record<Value, string>;
  onChange: (value: Value) => void;
};

function Choice<Value extends string>({ label, value, options, disabled, onChange }: ChoiceProps<Value>) {
  return (
    <Field label={label}>
      {(attributes) => (
        <Select
          {...attributes}
          value={value}
          disabled={disabled}
          onChange={(event) => onChange(event.target.value as Value)}
        >
          {(Object.entries(options) as [Value, string][]).map(([key, text]) => (
            <option key={key} value={key}>
              {text}
            </option>
          ))}
        </Select>
      )}
    </Field>
  );
}

type NumberFieldProps = { label: string; whole?: boolean; disabled?: boolean } & (
  | { optional: true; value?: number; onChange: (value: number | undefined) => void }
  | { optional?: false; value: number; onChange: (value: number) => void }
);

/** Keeps what is typed; passes on only complete numbers. */
function NumberField({ label, whole, disabled, ...props }: NumberFieldProps) {
  const t = useTranslations("studio.form");
  const decimal = useLocale() === "tr" ? "," : ".";
  const [typed, setTyped] = useState<string | null>(null);
  const shown =
    typed ?? (props.value === undefined ? "" : String(props.value).replace(".", decimal));

  const problemIn = (text: string) => {
    if (text.trim() === "") return props.optional ? undefined : t("numberNeeded");
    const number = Number(text.replace(",", "."));
    if (!Number.isFinite(number) || number < 0) return t("numberNeeded");
    return whole && !Number.isInteger(number) ? t("wholeNeeded") : undefined;
  };

  return (
    <Field label={label} error={problemIn(shown)}>
      {(attributes) => (
        <Input
          {...attributes}
          inputMode={whole ? "numeric" : "decimal"}
          className="tabular-nums"
          disabled={disabled}
          value={shown}
          onChange={(event) => {
            const text = event.target.value;
            setTyped(text);
            if (problemIn(text)) return;
            if (text.trim() !== "") props.onChange(Number(text.replace(",", ".")));
            else if (props.optional) props.onChange(undefined);
          }}
          onBlur={() => !problemIn(shown) && setTyped(null)}
        />
      )}
    </Field>
  );
}

type StructureProps = { structure: Structure; onChange: (structure: Structure) => void };

function StructureFields({ structure, onChange }: StructureProps) {
  const t = useTranslations("studio.form");
  const starts: Record<Structure["kind"], Structure> = {
    plain: { kind: "plain" },
    rib: { kind: "rib", knit: 2, purl: 2 },
    jacquard: { kind: "jacquard", back: "floats" },
  };
  return (
    <>
      <Choice
        label={t("structure")}
        value={structure.kind}
        options={{ plain: t("plain"), rib: t("rib"), jacquard: t("jacquard") }}
        onChange={(kind) => onChange(starts[kind])}
      />
      {structure.kind === "rib" && (
        <>
          <NumberField
            label={t("knit")}
            whole
            value={structure.knit}
            onChange={(knit) => onChange({ ...structure, knit })}
          />
          <NumberField
            label={t("purl")}
            whole
            value={structure.purl}
            onChange={(purl) => onChange({ ...structure, purl })}
          />
        </>
      )}
      {structure.kind === "jacquard" && (
        <Choice
          label={t("back")}
          value={structure.back}
          options={{ floats: t("floats"), knitted: t("knitted") }}
          onChange={(back) => onChange({ kind: "jacquard", back })}
        />
      )}
    </>
  );
}

type ClosingProps = {
  closing?: CrownClosing;
  onChange: (closing: CrownClosing | undefined) => void;
};

function ClosingFields({ closing, onChange }: ClosingProps) {
  const t = useTranslations("studio.form");
  const starts = {
    unstated: undefined,
    darts: { kind: "darts", count: 4, height_mm: 90 },
    gathered: { kind: "gathered" },
    seam: { kind: "seam" },
  } as const;
  return (
    <>
      <Choice
        label={t("closing")}
        value={closing?.kind ?? "unstated"}
        options={{
          unstated: t("unstated"),
          darts: t("darts"),
          gathered: t("gathered"),
          seam: t("seamClosing"),
        }}
        onChange={(kind) => onChange(starts[kind])}
      />
      {closing?.kind === "darts" && (
        <>
          <NumberField
            label={t("dartCount")}
            whole
            value={closing.count}
            onChange={(count) => onChange({ ...closing, count })}
          />
          <NumberField
            label={t("dartHeight")}
            value={closing.height_mm}
            onChange={(height_mm) => onChange({ ...closing, height_mm })}
          />
        </>
      )}
    </>
  );
}

type Gauge = BeanieSettings["body"]["gauge"];
type GaugeProps = { title: string; gauge: Gauge; onChange: (gauge: Gauge) => void };

function GaugeGroup({ title, gauge, onChange }: GaugeProps) {
  const t = useTranslations("studio.form");
  return (
    <Group title={title} text={t("gaugeText")}>
      <NumberField
        label={t("stitches")}
        value={gauge.wales_per_10cm}
        onChange={(wales_per_10cm) => onChange({ ...gauge, wales_per_10cm, source: "estimated" })}
      />
      <NumberField
        label={t("rows")}
        value={gauge.courses_per_10cm}
        onChange={(courses_per_10cm) =>
          onChange({ ...gauge, courses_per_10cm, source: "estimated" })
        }
      />
      <label className="col-span-2 flex items-start gap-2 text-sm">
        <input
          type="checkbox"
          className="mt-0.5 size-4 accent-brand"
          checked={gauge.source === "user_confirmed"}
          onChange={(event) =>
            onChange({ ...gauge, source: event.target.checked ? "user_confirmed" : "estimated" })
          }
        />
        {t("confirmed")}
      </label>
    </Group>
  );
}

type Motif = NonNullable<BeanieSettings["motif"]>;
type MotifProps = {
  image?: string;
  motif: Motif;
  calculated?: MotifView;
  palette: DesignPreview["colors"];
  onChange: (change: Partial<Motif>, image?: string) => void;
};

function MotifFields({ image, motif, calculated, palette, onChange }: MotifProps) {
  const t = useTranslations("studio.form");
  const input = useRef<HTMLInputElement>(null);
  const [editing, setEditing] = useState<{ motif: MotifView; yarns: DesignPreview["colors"] }>();
  const [removing, setRemoving] = useState(false);
  // A new image, width or number of colours makes a new grid, so corrections come off first.
  const corrected = Boolean(motif.grid);
  // Yarns belong to colours, which another image or number of colours can remove.
  const locked = corrected || Boolean(motif.yarns);

  const load = (file: File) => {
    if (!["image/png", "image/jpeg"].includes(file.type) || file.size > MAX_MOTIF_BYTES) {
      toast.error(t("imageLimit"));
      return;
    }
    const reader = new FileReader();
    reader.onload = () => onChange({ image: file.name }, String(reader.result).split(",")[1]);
    reader.readAsDataURL(file);
  };

  return (
    <>
      <div className="col-span-2 flex items-center gap-3">
        {image && (
          // A data address needs no image optimisation.
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={`data:image/*;base64,${image}`}
            alt={t("motifAlt")}
            className="size-16 rounded border border-line object-contain"
          />
        )}
        <div className="grid min-w-0 gap-1">
          <p className="truncate text-sm">{motif.image}</p>
          <Button disabled={locked} onClick={() => input.current?.click()}>
            <Upload aria-hidden /> {t("chooseImage")}
          </Button>
          <input
            ref={input}
            type="file"
            accept="image/png,image/jpeg"
            className="hidden"
            aria-label={t("chooseImage")}
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) load(file);
              event.target.value = "";
            }}
          />
        </div>
      </div>
      <p className="col-span-2 text-xs text-ink-muted">{t("imageHint")}</p>
      <NumberField
        label={t("motifStitches")}
        whole
        disabled={corrected}
        value={motif.stitches}
        onChange={(stitches) => onChange({ stitches })}
      />
      <NumberField
        label={t("motifColors")}
        whole
        disabled={locked}
        value={motif.max_colors}
        onChange={(max_colors) => onChange({ max_colors })}
      />
      <div className="col-span-2">
        <Choice
          label={t("placement")}
          value={motif.placement}
          options={{ repeated: t("repeated"), centered: t("centered") }}
          onChange={(placement) => onChange({ placement })}
        />
      </div>
      <div className="col-span-2 grid justify-items-start gap-2">
        <Button
          disabled={!calculated}
          onClick={() => calculated && setEditing({ motif: calculated, yarns: palette })}
        >
          <Grid3x3 aria-hidden /> {t("editStitches")}
        </Button>
        {corrected ? (
          <>
            <p className="text-xs text-ink-muted">{t("corrected")}</p>
            {calculated && calculated.image_rows !== calculated.rows.length && (
              <p className="text-xs text-warn-ink">
                {t("stretched", { rows: calculated.rows.length, needed: calculated.image_rows })}
              </p>
            )}
            <Button variant="danger" onClick={() => setRemoving(true)}>
              {t("removeCorrections")}
            </Button>
          </>
        ) : (
          <p className="text-xs text-ink-muted">{t("editHint")}</p>
        )}
      </div>
      {editing && (
        <MotifEditor
          {...editing}
          onApply={({ colors, rows }) => {
            onChange({ grid: { colors, rows } });
            setEditing(undefined);
          }}
          onClose={() => setEditing(undefined)}
        />
      )}
      <ConfirmDialog
        open={removing}
        onOpenChange={setRemoving}
        title={t("removeCorrectionsTitle")}
        description={t("removeCorrectionsText")}
        confirmLabel={t("removeCorrections")}
        onConfirm={() => onChange({ grid: undefined })}
      />
    </>
  );
}

type YarnProps = {
  motif: Motif;
  calculated: MotifView;
  palette: DesignPreview["colors"];
  onChange: (yarns: Motif["yarns"]) => void;
};

/** The real yarn for each colour of the motif. */
function YarnFields({ motif, calculated, palette, onChange }: YarnProps) {
  const t = useTranslations("studio.form");
  const [removing, setRemoving] = useState(false);

  return (
    <Group title={t("yarns")} text={t("yarnsText")}>
      {calculated.colors.map((color, index) => {
        const yarn = yarnAt(motif.yarns, calculated, index);
        const number = index + 1;
        const change = (details: Parameters<typeof withYarn>[3]) =>
          onChange(withYarn(motif.yarns, calculated, index, details));
        return (
          <div
            key={index}
            role="group"
            aria-label={t("yarnNumber", { number })}
            className="col-span-2 grid grid-cols-[minmax(0,1fr)_4rem] gap-x-3 gap-y-2"
          >
            <Field label={t("yarnName", { number })} className="col-span-2">
              {(attributes) => (
                <Input
                  {...attributes}
                  maxLength={MAX_YARN_TEXT}
                  placeholder={yarn?.name ? undefined : palette[index]?.name}
                  value={yarn?.name ?? ""}
                  onChange={(event) => change({ name: event.target.value })}
                />
              )}
            </Field>
            <Field label={t("yarnCode")}>
              {(attributes) => (
                <Input
                  {...attributes}
                  maxLength={MAX_YARN_TEXT}
                  value={yarn?.yarn_reference ?? ""}
                  onChange={(event) => change({ yarn_reference: event.target.value })}
                />
              )}
            </Field>
            <Field label={t("screen")}>
              {(attributes) => (
                <Input
                  {...attributes}
                  type="color"
                  className="px-1 py-1"
                  value={(yarn?.display_hex ?? color).toLowerCase()}
                  onChange={(event) => change({ display_hex: event.target.value.toUpperCase() })}
                />
              )}
            </Field>
          </div>
        );
      })}
      {motif.yarns && (
        <div className="col-span-2 grid justify-items-start gap-2">
          <p className="text-xs text-ink-muted">{t("yarnsLocked")}</p>
          <Button variant="danger" onClick={() => setRemoving(true)}>
            {t("removeYarns")}
          </Button>
        </div>
      )}
      <ConfirmDialog
        open={removing}
        onOpenChange={setRemoving}
        title={t("removeYarnsTitle")}
        description={t("removeYarnsText")}
        confirmLabel={t("removeYarns")}
        onConfirm={() => onChange(undefined)}
      />
    </Group>
  );
}
