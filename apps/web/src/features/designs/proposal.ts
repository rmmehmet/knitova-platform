import type { BeanieSettings, Gauge, Structure } from "./types";

type Proposed<Value> = { quote: string; value: Value };

type ProposedSize = Proposed<number> & {
  stated_mm: number;
  measured_on: "finished" | "fabric";
  /** Set when the size was calculated for this number of layers. */
  layers: 1 | 2 | null;
};

/** Values read from a description. All are estimates until the user accepts them. */
export type ProposedValues = {
  layers: Proposed<1 | 2> | null;
  construction: Proposed<BeanieSettings["construction"]> | null;
  width_mm: ProposedSize | null;
  height_mm: ProposedSize | null;
  turn_up_mm: Proposed<number> | null;
  structure: Proposed<Structure> | null;
  color: { quote: string; name: string; display_hex: string } | null;
  gauge: Proposed<Gauge> | null;
};
export type ProposalField = keyof ProposedValues;
export type Proposal = ProposedValues & {
  missing: ProposalField[];
  unclear: ProposalField[];
  other_wishes: string[];
};

/** In the order of the form. */
export const PROPOSAL_FIELDS = [
  "color",
  "layers",
  "construction",
  "width_mm",
  "height_mm",
  "turn_up_mm",
  "structure",
  "gauge",
] as const satisfies ProposalField[];

type Accepted = ReadonlySet<ProposalField>;

/** Why a proposed value does not fit the design as it will be, or undefined when it fits. */
export function blockedBy(
  field: ProposalField,
  proposal: Proposal,
  accepted: Accepted,
  settings: BeanieSettings,
): "motif" | "layers" | "parts" | undefined {
  if ((field === "color" || field === "structure") && settings.motif) return "motif";
  if (field !== "height_mm" || !proposal.height_mm) return undefined;
  const layers = (accepted.has("layers") && proposal.layers?.value) || settings.layers;
  const needed = proposal.height_mm.layers;
  if (needed && needed !== layers) return "layers";
  // The form asks for the body alone when a cuff or crown is knitted separately.
  return layers === 1 && (settings.cuff || settings.crown?.length) ? "parts" : undefined;
}

/** The settings with the accepted values. Everything else stays as it is. */
export function applied(
  proposal: Proposal,
  accepted: Accepted,
  settings: BeanieSettings,
): BeanieSettings {
  const usable = <Field extends ProposalField>(field: Field): ProposedValues[Field] | null =>
    accepted.has(field) && !blockedBy(field, proposal, accepted, settings) ? proposal[field] : null;

  const next = { ...settings, body: { ...settings.body } };
  const layers = usable("layers");
  if (layers) next.layers = layers.value;
  // A cuff or shaped crown is not supported with two layers.
  if (layers?.value === 2) Object.assign(next, { cuff: undefined, crown: undefined });
  const construction = usable("construction");
  if (construction) next.construction = construction.value;
  if (construction?.value === "seamless") next.seam_stitches_per_side = 0;
  next.width_mm = usable("width_mm")?.value ?? next.width_mm;
  next.body.height_mm = usable("height_mm")?.value ?? next.body.height_mm;
  const turnUp = usable("turn_up_mm");
  if (turnUp) next.turn_up_mm = turnUp.value;
  next.body.structure = usable("structure")?.value ?? next.body.structure;
  next.body.gauge = usable("gauge")?.value ?? next.body.gauge;
  const color = usable("color");
  if (color) next.colors = [{ name: color.name, display_hex: color.display_hex }];
  return next;
}
