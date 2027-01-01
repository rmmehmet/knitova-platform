import type { BeanieSettings } from "@/demo/types";

/** The answer of POST /api/v1/designs/preview. Sections are in knitting order. */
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
  colors: { name: string; display_hex: string }[];
  facts: { label: string; value: string }[];
  differences: { kind: "cuff" | "body" | "crown"; width_mm: number | null; height_mm: number }[];
  leftover_stitches: number;
  leftover_rows: number;
  problems: {
    severity: "error" | "warning";
    heading: string;
    advice: string;
    locations: string;
  }[];
  not_checked: string[];
  can_export: boolean;
};

/** The settings cannot be knitted. The messages come from the engine. */
export class SettingsProblem extends Error {
  constructor(readonly messages: string[]) {
    super(messages.join(" "));
  }
}

/** The API did not answer as expected, most likely because it is not running. */
export class EngineOffline extends Error {}

export type DesignRequest = { settings: BeanieSettings; motif?: string; language: string };

async function post(path: string, { settings, motif, language }: DesignRequest, signal?: AbortSignal) {
  let response: Response;
  try {
    response = await fetch(`/api/v1/designs/${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ settings, motif_base64: motif ?? null, language }),
      signal,
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new EngineOffline();
  }
  if (response.ok) return response;
  const body: unknown = await response.json().catch(() => null);
  if (response.status === 422 && body && typeof body === "object" && "messages" in body) {
    throw new SettingsProblem(body.messages as string[]);
  }
  throw new EngineOffline();
}

export const fetchPreview = async (request: DesignRequest, signal?: AbortSignal) =>
  (await (await post("preview", request, signal)).json()) as DesignPreview;

export async function downloadPackage(request: DesignRequest, fileName: string) {
  const url = URL.createObjectURL(await (await post("package", request)).blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = `${fileName}.zip`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}
