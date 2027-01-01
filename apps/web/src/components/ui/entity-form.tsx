"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useTranslations } from "next-intl";
import { type DefaultValues, type FieldValues, type Path, type Resolver, useForm } from "react-hook-form";
import type { z } from "zod";

import { useErrorText } from "@/features/session/api";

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
  /** May be slow. An error stays in the form, so that nothing typed is lost. */
  onSubmit: (values: Values) => void | Promise<void>;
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
  const errorText = useErrorText();
  const { register, handleSubmit, formState, setError } = useForm<Values>({
    resolver: zodResolver(schema) as unknown as Resolver<Values>,
    defaultValues,
    mode: "onTouched",
  });

  const message = (name: string) => {
    const error = formState.errors[name];
    if (!error) return undefined;
    if (error.message === "passwordLength") return t("passwordLength");
    if (error.message === "machineValue") return t("machineValue");
    if (error.message === "wholeNumber") return t("wholeNumber");
    if (error.type === "invalid_format") return t("invalidEmail");
    if (error.type === "custom") return t("mismatch");
    return t("required");
  };

  const submit = async (values: Values) => {
    try {
      await onSubmit(values);
    } catch (error) {
      setError("root", { message: errorText(error) });
    }
  };

  return (
    <form onSubmit={handleSubmit(submit)} noValidate className="grid gap-4">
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
      {formState.errors.root && (
        <p role="alert" className="rounded-md bg-danger-wash px-3 py-2 text-sm text-danger-ink">
          {formState.errors.root.message}
        </p>
      )}
      {!disabled && (
        <Button
          type="submit"
          disabled={formState.isSubmitting}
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
