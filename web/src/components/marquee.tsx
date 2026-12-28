"use client";

import React from "react";
import { cn } from "@/lib/utils";

interface MarqueeProps extends React.HTMLAttributes<HTMLDivElement> {
  duration?: number;
  pauseOnHover?: boolean;
  direction?: "left" | "right" | "up" | "down";
  fade?: boolean;
  fadeAmount?: number;
}

/** Repete o conteúdo até cada metade cobrir o container, para o loop em -50% não deixar buraco. */
export function Marquee({
  children,
  className,
  duration = 20,
  pauseOnHover = false,
  direction = "left",
  fade = true,
  fadeAmount = 10,
  ...props
}: MarqueeProps) {
  const containerRef = React.useRef<HTMLDivElement>(null);
  const grupoRef = React.useRef<HTMLDivElement>(null);
  const [isPaused, setIsPaused] = React.useState(false);
  const [porMetade, setPorMetade] = React.useState(1);

  const items = React.Children.toArray(children);
  const isVertical = direction === "up" || direction === "down";

  React.useLayoutEffect(() => {
    const container = containerRef.current;
    const grupo = grupoRef.current;
    if (!container || !grupo) return;

    function recalcular() {
      if (!container || !grupo) return;
      const tamanhoContainer = isVertical ? container.clientHeight : container.clientWidth;
      const tamanhoUmaPassagem = (isVertical ? grupo.scrollHeight : grupo.scrollWidth) / porMetade;
      if (tamanhoContainer <= 0 || tamanhoUmaPassagem <= 0) {
        setPorMetade(1);
        return;
      }
      setPorMetade(Math.max(1, Math.ceil(tamanhoContainer / tamanhoUmaPassagem)));
    }

    recalcular();
    const observer = typeof ResizeObserver !== "undefined" ? new ResizeObserver(recalcular) : null;
    observer?.observe(container);
    observer?.observe(grupo);
    window.addEventListener("resize", recalcular);
    return () => {
      observer?.disconnect();
      window.removeEventListener("resize", recalcular);
    };
  }, [children, isVertical, porMetade]);

  const faixa = Array.from({ length: porMetade }, (_, ciclo) =>
    items.map((item, index) => (
      <div key={`${ciclo}-${index}`} className={cn("flex shrink-0", isVertical && "w-full")}>
        {item}
      </div>
    )),
  );

  return (
    <>
      <style>
        {`
        @keyframes scroll {
          from { transform: translateX(0); }
          to { transform: translateX(-50%); }
        }

        @keyframes scroll-reverse {
          from { transform: translateX(-50%); }
          to { transform: translateX(0); }
        }

        @keyframes scroll-y {
          from { transform: translateY(0); }
          to { transform: translateY(-50%); }
        }

        @keyframes scroll-y-reverse {
          from { transform: translateY(-50%); }
          to { transform: translateY(0); }
        }

        .marquee-scroller {
          display: flex;
          width: max-content;
          animation: ${
          isVertical
            ? (direction === "up" ? "scroll-y" : "scroll-y-reverse")
            : (direction === "left" ? "scroll" : "scroll-reverse")
        } ${duration}s linear infinite;
        }

        .marquee-scroller.paused {
          animation-play-state: paused;
        }
      `}
      </style>
      <div
        ref={containerRef}
        className={cn(
          "relative flex w-full overflow-hidden",
          isVertical && "flex-col",
          className,
        )}
        style={{
          ...(fade && {
            maskImage: isVertical
              ? `linear-gradient(to bottom, transparent 0%, black ${fadeAmount}%, black ${
                100 - fadeAmount
              }%, transparent 100%)`
              : `linear-gradient(to right, transparent 0%, black ${fadeAmount}%, black ${
                100 - fadeAmount
              }%, transparent 100%)`,
            WebkitMaskImage: isVertical
              ? `linear-gradient(to bottom, transparent 0%, black ${fadeAmount}%, black ${
                100 - fadeAmount
              }%, transparent 100%)`
              : `linear-gradient(to right, transparent 0%, black ${fadeAmount}%, black ${
                100 - fadeAmount
              }%, transparent 100%)`,
          }),
        }}
        onMouseEnter={() => pauseOnHover && setIsPaused(true)}
        onMouseLeave={() => pauseOnHover && setIsPaused(false)}
        {...props}
      >
        <div
          className={cn(
            "marquee-scroller flex shrink-0",
            isVertical && "flex-col",
            isPaused && "paused",
          )}
        >
          <div ref={grupoRef} className={cn("flex shrink-0", isVertical && "flex-col")}>
            {faixa}
          </div>
          <div className={cn("flex shrink-0", isVertical && "flex-col")} aria-hidden="true">
            {faixa}
          </div>
        </div>
      </div>
    </>
  );
}
