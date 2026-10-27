"use client";

import React, { useState } from "react";
import { cn } from "@/lib/utils";
import { EyeIcon, EyeOffIcon } from "lucide-react";

type RingColor = "muted" | "primary" | "destructive";

interface LabelInputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  ringColor?: RingColor;
  containerClassName?: string;
}

const ringColorMap: Record<RingColor, string> = {
  muted: "focus:ring-muted",
  primary: "focus:ring-primary/30 focus:border-primary",
  destructive: "focus:ring-destructive",
};

/** Spell UI, adaptado: cores do tema, rótulo ligado ao campo e textos em português. */
export function LabelInput({
  label = "",
  ringColor = "primary",
  containerClassName,
  className,
  type = "text",
  placeholder = " ",
  id,
  ...props
}: LabelInputProps) {
  const [isVisible, setIsVisible] = useState(false);
  const isPasswordType = type === "password";
  const inputType = isPasswordType ? (isVisible ? "text" : "password") : type;

  return (
    <div className={cn("group relative w-full", className, containerClassName)}>
      <input
        id={id}
        className={cn(
          "block outline-none peer text-foreground bg-background w-full px-3.5 h-12 text-base rounded-xl border border-input focus:ring-2 transition-[box-shadow,border-color] autofill:shadow-[inset_0_0_0px_1000px_var(--color-background)]",
          isPasswordType && "pr-10",
          ringColorMap[ringColor],
        )}
        placeholder={placeholder}
        type={inputType}
        {...props}
      />
      <label
        htmlFor={id}
        className="absolute block inset-y-0 m-0 px-1.5 bg-background text-base font-normal left-[9px] h-fit text-nowrap my-auto -translate-y-[24px] peer-focus:-translate-y-[24px] text-muted-foreground pointer-events-none transition-transform duration-200 scale-[.8] origin-top-left peer-placeholder-shown:scale-100 peer-focus:scale-[.8] peer-placeholder-shown:translate-y-0"
      >
        {label}
      </label>
      {isPasswordType && (
        <button
          className="text-muted-foreground/80 hover:text-foreground focus-visible:ring-ring/50 absolute inset-y-0 end-0 m-0 flex h-full w-10 items-center justify-center rounded-e-xl border-0 bg-transparent p-0 transition-[color,box-shadow] outline-none focus:z-10 focus-visible:ring-[3px]"
          type="button"
          onClick={() => setIsVisible(!isVisible)}
          aria-label={isVisible ? "Ocultar senha" : "Mostrar senha"}
          aria-pressed={isVisible}
        >
          {isVisible ? <EyeOffIcon size={16} aria-hidden="true" /> : <EyeIcon size={16} aria-hidden="true" />}
        </button>
      )}
    </div>
  );
}

export default LabelInput;
