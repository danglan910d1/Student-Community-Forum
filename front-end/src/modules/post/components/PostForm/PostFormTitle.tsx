// modules/post/components/PostForm/PostFormTitle.tsx
"use client";

import { useFormContext, Controller, Path, FieldValues } from "react-hook-form";
import { Field, FieldLabel, FieldError } from "@/components/ui/field";
import { Input } from "@/components/ui/input";

interface PostFormTitleProps<T extends FieldValues> {
  name: Path<T>;
  label: string;
  placeholder?: string;
  disabled?: boolean;
}

export function PostFormTitle<T extends FieldValues>({
  name,
  label,
  placeholder,
  disabled = false,
}: PostFormTitleProps<T>) {
  const {
    control,
    formState: { errors },
  } = useFormContext<T>();

  const error = errors[name]?.message as string | undefined;

  return (
    <Field>
      <FieldLabel htmlFor={name as string} className="font-bold text-md">
        {label}
      </FieldLabel>
      <Controller
        name={name}
        control={control}
        render={({ field }) => (
          <Input
            {...field}
            id={name as string}
            value={field.value || ""}
            disabled={disabled}
            placeholder={placeholder}
            autoComplete="off"
            className={`border h-11 rounded-sm ${error ? "border-red-500" : ""}`}
          />
        )}
      />
      {error && <FieldError>{error}</FieldError>}
    </Field>
  );
}
