import { ChangeEvent, useRef, useState } from "react";
import { extractFile } from "../extract";

export type Anexo = ReturnType<typeof useAnexo>;

/** O texto extraído do PDF ou do .txt, que segue uma vez com a próxima mensagem. */
export function useAnexo(setErro: (texto: string) => void) {
  const [documento, setDocumento] = useState("");
  const [arquivo, setArquivo] = useState("");
  const [extraindo, setExtraindo] = useState(false);
  const arquivoRef = useRef<HTMLInputElement>(null);

  async function onFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    setErro("");
    if (!file) {
      setDocumento("");
      setArquivo("");
      return;
    }
    setExtraindo(true);
    try {
      const extracted = await extractFile(file);
      setDocumento(extracted.text);
      setArquivo(extracted.clipped ? `${file.name} · trecho inicial` : file.name);
    } catch (error) {
      setDocumento("");
      setArquivo("");
      event.target.value = "";
      setErro(error instanceof Error ? error.message : "Não consegui ler o arquivo.");
    } finally {
      setExtraindo(false);
    }
  }

  function limpar() {
    setDocumento("");
    setArquivo("");
    if (arquivoRef.current) {
      arquivoRef.current.value = "";
    }
  }

  return { documento, arquivo, extraindo, arquivoRef, onFile, limpar };
}
