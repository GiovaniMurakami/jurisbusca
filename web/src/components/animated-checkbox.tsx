"use client";

import { motion } from "motion/react";
import { useId, useState, type ReactNode } from "react";
import { cn } from "@/lib/utils";

interface AnimatedCheckboxProps {
  children: ReactNode;
  checked?: boolean;
  defaultChecked?: boolean;
  className?: string;
  /** Risca o texto ao marcar, como numa lista de tarefas. */
  strike?: boolean;
  onCheckedChange?: (checked: boolean) => void;
}

const springTransition = {
  type: "spring" as const,
  duration: 0.4,
  bounce: 0.2,
};

/** Spell UI, adaptado: caixa acessível pelo teclado, texto com links e o risco opcional. */
export function AnimatedCheckbox({
  children,
  checked: controlado,
  defaultChecked = false,
  className,
  strike = true,
  onCheckedChange,
}: AnimatedCheckboxProps) {
  const [interno, setInterno] = useState(defaultChecked);
  const checked = controlado ?? interno;
  const rotulo = useId();

  const alternar = () => {
    const novo = !checked;
    setInterno(novo);
    onCheckedChange?.(novo);
  };

  return (
    <div className={cn("flex items-start gap-3 select-none", className)}>
      <button
        type="button"
        role="checkbox"
        aria-checked={checked}
        aria-labelledby={rotulo}
        onClick={alternar}
        className={cn(
          "m-0 mt-[3px] size-4.5 min-h-0 min-w-0 shrink-0 cursor-pointer rounded-[6px] p-0 flex items-center justify-center border-[1.5px] transition-colors duration-200 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring",
          checked ? "bg-primary border-transparent" : "bg-transparent border-muted-foreground/40 hover:border-muted-foreground/60",
        )}
      >
        <svg viewBox="0 0 20 20" className="size-full text-primary-foreground" aria-hidden="true">
          <motion.path
            d="M 0 4.5 L 3.182 8 L 10 0"
            fill="transparent"
            stroke="currentColor"
            strokeWidth={1.5}
            strokeLinecap="round"
            strokeLinejoin="round"
            transform="translate(5 6)"
            initial={{ pathLength: checked ? 1 : 0, opacity: checked ? 1 : 0 }}
            animate={{ pathLength: checked ? 1 : 0, opacity: checked ? 1 : 0 }}
            transition={{ pathLength: { ease: "easeOut", duration: 0.3 }, opacity: { duration: 0 } }}
          />
        </svg>
      </button>
      <span className="relative cursor-pointer" id={rotulo} onClick={alternar}>
        <span className={cn("transition-colors duration-200", strike && checked ? "text-muted-foreground" : "text-foreground")}>
          {children}
        </span>
        {strike ? (
          <motion.span
            className="absolute left-0 top-1/2 h-[1.5px] bg-muted-foreground -translate-y-1/2"
            initial={{ width: checked ? "100%" : 0, opacity: checked ? 1 : 0 }}
            animate={{ width: checked ? "100%" : 0, opacity: checked ? 1 : 0 }}
            transition={springTransition}
          />
        ) : null}
      </span>
    </div>
  );
}
