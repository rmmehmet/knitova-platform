"use client";

import { useLocale, useTranslations } from "next-intl";
import { toast } from "sonner";
import { z } from "zod";

import { FormDialog } from "@/components/app/form-dialog";

import { downloadMachineTrial, type TrialValues } from "./engine";

const MAX_VALUE = 999; // The limit of the API.
const whole = z
  .string()
  .trim()
  .refine((text) => /^\d+$/.test(text) && +text >= 1 && +text <= MAX_VALUE, {
    message: "machineValue",
  });
const SCHEMA = z.object({ gauge: whole, carrier: whole, speed: whole, stitch_length: whole });

type Props = {
  versionPath: string;
  fileName: string;
  /** Free text of the chosen machine. It is filled in only when it is a plain number. */
  machineGauge?: string;
  onClose: () => void;
};

/** Ask for the machine values, with the warning that these files were never tested. */
export function MachineTrialDialog({ versionPath, fileName, machineGauge = "", onClose }: Props) {
  const t = useTranslations("machineTrial");
  const language = useLocale();
  return (
    <FormDialog<TrialValues>
      open
      onOpenChange={(open) => !open && onClose()}
      title={t("title")}
      description={t("text")}
      notice={t("warning")}
      schema={SCHEMA}
      defaultValues={{
        gauge: /^\d+$/.test(machineGauge) ? machineGauge : "",
        carrier: "",
        speed: "",
        stitch_length: "",
      }}
      fields={[
        { name: "gauge", label: t("gauge") },
        { name: "carrier", label: t("carrier"), hint: t("carrierHint") },
        { name: "speed", label: t("speed"), hint: t("valueHint") },
        { name: "stitch_length", label: t("stitchLength"), hint: t("valueHint") },
      ]}
      submitLabel={t("download")}
      onSubmit={async (values) => {
        await downloadMachineTrial(versionPath, language, fileName, values);
        toast(t("done"));
      }}
    />
  );
}
