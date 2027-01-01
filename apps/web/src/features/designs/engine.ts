import { api, send } from "@/features/session/api";

import type { BeanieSettings, MotifGrid } from "./types";

/** One motif, and the rows its image would need at this gauge. */
export type MotifView = MotifGrid & {
  image_rows: number;
  /** For each colour, the position of its yarn in the settings. */
  yarns: (number | null)[];
  width_mm: number;
  height_mm: number;
};

/** The answer of the preview. Sections are in knitting order. */
export type DesignPreview = {
  sections: {
    kind: "cuff" | "body" | "crown";
    stitches: number;
    rows: number;
    width_mm: number;
    height_mm: number;
    png_base64: string;
  }[];
  lines: { kind: "bottom_edge" | "turn_up"; height_mm: number }[];
  colors: { name: string; display_hex: string; yarn_reference: string | null }[];
  facts: { label: string; value: string }[];
  differences: { kind: "cuff" | "body" | "crown"; width_mm: number | null; height_mm: number }[];
  leftover_stitches: number;
  leftover_rows: number;
  motif: MotifView | null;
  problems: {
    severity: "error" | "warning";
    heading: string;
    advice: string;
    locations: string;
  }[];
  not_checked: string[];
  can_export: boolean;
};

/** Settings with the image data of the motif, as they are edited on the screen. */
export type Draft = { settings: BeanieSettings; motif?: string };

/** The same fields for every request that calculates a design. */
export const designBody = ({ settings, motif }: Draft, language: string) => ({
  settings,
  motif_base64: motif ?? null,
  language,
});

export const fetchPreview = (
  companyId: string,
  draft: Draft,
  language: string,
  signal?: AbortSignal,
) =>
  api<DesignPreview>(
    "POST",
    `/companies/${companyId}/designs/preview`,
    designBody(draft, language),
    signal,
  );

/** Download the package of a saved version. `versionPath` is its address in the API. */
export const downloadPackage = (versionPath: string, language: string, fileName: string) =>
  download(`${versionPath}/package?language=${language}`, fileName);

/** What the person states about the machine. There are no defaults. */
export type TrialValues = {
  gauge: string;
  carrier: string;
  speed: string;
  stitch_length: string;
};

/** Download untested machine files of a saved version. */
export const downloadMachineTrial = (
  versionPath: string,
  language: string,
  fileName: string,
  values: TrialValues,
) =>
  download(
    `${versionPath}/machine-trial?${new URLSearchParams({ ...values, language })}`,
    `${fileName}-machine-trial`,
  );

async function download(path: string, fileName: string) {
  const answer = await send("GET", path);
  const url = URL.createObjectURL(await answer.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = `${fileName}.zip`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}
