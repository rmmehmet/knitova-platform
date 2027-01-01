"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useTranslations } from "next-intl";
import { type DefaultValues, type FieldValues, type Path, type Resolver, useForm } from "react-hook-form";
import type { z } from "zod";

import { Button } from "./button";
import { Field, Input, Select, Textarea } from "./field";

export type FormField<Values> = {
  name: Path<Values>;
  label: string;
  hint?: string;
  type?: "text" | "email" | "password" | "textarea";
  autoComplete?: string;
  options?: { value: string; label: string }[];
};

type EntityFormProps<Values extends FieldValues> = {
  schema: z.ZodType<Values, Values>;
  fields: FormField<Values>[];
  defaultValues: DefaultValues<Values>;
  submitLabel: string;
  onSubmit: (values: Values) => void;
  wide?: boolean;
  disabled?: boolean;
};

/** A labelled form with messages beside each field. */
export function EntityForm<Values extends FieldValues>({
  schema,
  fields,
  defaultValues,
  submitLabel,
  onSubmit,
  wide,
  disabled,
}: EntityFormProps<Values>) {
  const t = useTranslations("form");
  const { register, handleSubmit, formState } = useForm<Values>({
    resolver: zodResolver(schema) as unknown as Resolver<Values>,
    defaultValues,
    mode: "onTouched",
  });

  const message = (name: string) => {
    const error = formState.errors[name];
    if (!error) return undefined;
    if (error.type === "invalid_format") return t("invalidEmail");
    if (error.type === "custom") return t("mismatch");
    return t("required");
  };

  return (
    <form onSubmit={handleSubmit((values) => onSubmit(values))} noValidate className="grid gap-4">
      {fields.map(({ name, label, hint, type = "text", autoComplete, options }) => (
        <Field key={name} label={label} hint={hint} error={message(name)}>
          {(attributes) =>
            options ? (
              <Select {...attributes} {...register(name)} disabled={disabled}>
                {options.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </Select>
            ) : type === "textarea" ? (
              <Textarea {...attributes} {...register(name)} disabled={disabled} />
            ) : (
              <Input
                {...attributes}
                {...register(name)}
                type={type}
                autoComplete={autoComplete}
                disabled={disabled}
              />
            )
          }
        </Field>
      ))}
      {!disabled && (
        <Button
          type="submit"
          variant="primary"
          size={wide ? "lg" : "md"}
          className={wide ? "mt-1 w-full" : "mt-1 justify-self-end"}
        >
          {submitLabel}
        </Button>
      )}
    </form>
  );
}
