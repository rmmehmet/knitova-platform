"use client";

import type { ComponentProps } from "react";
import type { FieldValues } from "react-hook-form";

import { Dialog } from "@/components/ui/dialog";
import { EntityForm } from "@/components/ui/entity-form";

type FormDialogProps<Values extends FieldValues> = ComponentProps<typeof EntityForm<Values>> & {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  description?: string;
  /** A warning that stays in view above the fields. */
  notice?: string;
};

export function FormDialog<Values extends FieldValues>({
  open,
  onOpenChange,
  title,
  description,
  notice,
  onSubmit,
  ...form
}: FormDialogProps<Values>) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange} title={title} description={description}>
      {notice && (
        <p className="mb-4 rounded-md bg-warn-wash px-3 py-2 text-sm text-warn-ink">{notice}</p>
      )}
      <EntityForm<Values>
        {...form}
        onSubmit={async (values) => {
          await onSubmit(values);
          onOpenChange(false);
        }}
      />
    </Dialog>
  );
}
