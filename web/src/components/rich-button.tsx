import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cn } from "@/lib/utils";

type Color = "default" | "blue";

type SizeVariant = "sm" | "default" | "lg";

interface RichButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  children: React.ReactNode;
  color?: Color;
  size?: SizeVariant;
  className?: string;
  asChild?: boolean;
}

const colorMap: Record<Color, string> = {
  default:
    "from-zinc-900/85 to-zinc-900 dark:from-zinc-100/85 dark:to-zinc-100",
  blue: "from-blue-600/85 to-blue-600 dark:from-blue-600/75",
};

const textShadowMap: Record<Color, string> = {
  default:
    "[text-shadow:0_1px_0_rgb(0,0,0)] dark:[text-shadow:0_1px_0_rgb(255,255,255)]",
  blue: "[text-shadow:0_1px_0_var(--color-blue-800)]",
};

const sizeMap: Record<SizeVariant, string> = {
  sm: "h-8 rounded-md gap-1.5 px-3 text-sm",
  default: "h-9 px-4 py-2 text-sm rounded-md",
  lg: "h-10 rounded-md px-6 text-base",
};

const RichButton = React.forwardRef<HTMLButtonElement, RichButtonProps>(
  (
    {
      children,
      color = "default",
      size = "default",
      className,
      asChild = false,
      ...props
    },
    ref,
  ) => {
    const Comp = asChild ? Slot : "button";
    const colorClasses = colorMap[color];
    const textShadowClasses = textShadowMap[color];
    const sizeClasses = sizeMap[size];
    const textColor = color === "default"
      ? "text-white dark:text-zinc-900"
      : "text-white";

    return (
      <Comp
        ref={ref}
        className={cn(
          "cursor-pointer inline-flex items-center justify-center gap-2 whitespace-nowrap font-medium focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring disabled:pointer-events-none disabled:opacity-50 [&_svg]:pointer-events-none [&_svg]:size-4 [&_svg]:shrink-0 inset-shadow-2xs inset-shadow-white/25 bg-linear-to-b dark:bg-linear-to-t border border-zinc-950/35 shadow-md shadow-zinc-950/20 ring-0 transition-[filter] duration-200 hover:brightness-110 active:brightness-95 dark:border-0 dark:border-zinc-950/50",
          colorClasses,
          sizeClasses,
          textColor,
          className,
        )}
        {...props}
      >
        {asChild
          ? children
          : typeof children === "string"
          ? (
            <span className={cn("relative", textShadowClasses)}>
              {children}
            </span>
          )
          : (
            <div
              className={cn(
                "relative flex items-center gap-2",
                textShadowClasses,
              )}
            >
              {children}
            </div>
          )}
      </Comp>
    );
  },
);

RichButton.displayName = "RichButton";

export { RichButton };
