import { useCallback, useLayoutEffect, useRef } from "react";

/** Uma função com a mesma referência entre renders, que chama sempre a versão mais recente. Deixa o memo dos filhos valer. */
export function useEstavel<A extends unknown[], R>(fazer: (...args: A) => R): (...args: A) => R {
  const atual = useRef(fazer);
  useLayoutEffect(() => {
    atual.current = fazer;
  });
  return useCallback((...args: A) => atual.current(...args), []);
}
