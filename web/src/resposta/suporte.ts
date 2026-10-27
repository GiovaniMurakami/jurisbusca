/** O que o navegador oferece para dicas ancoradas: interestfor, popover="hint" e anchor positioning. */

export const SUPORTA_INTEREST = typeof HTMLButtonElement !== "undefined" && "interestForElement" in HTMLButtonElement.prototype;
export const SUPORTA_HINT = (() => {
  if (typeof document === "undefined") {
    return false;
  }
  const teste = document.createElement("div");
  teste.setAttribute("popover", "hint");
  return teste.popover === "hint";
})();
export const SUPORTA_ANCORA = typeof CSS !== "undefined" && CSS.supports("position-area: block-end");
