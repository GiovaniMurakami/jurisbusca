import { useCallback, useEffect, useRef, useState } from "react";

type Trecho = { 0: { transcript: string } };

type Reconhecimento = {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  start: () => void;
  stop: () => void;
  abort: () => void;
  onresult: ((event: { results: ArrayLike<Trecho> }) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
};

type Construtor = new () => Reconhecimento;

function construtorDeFala(): Construtor | null {
  const janela = window as Window & {
    SpeechRecognition?: Construtor;
    webkitSpeechRecognition?: Construtor;
  };
  return janela.SpeechRecognition ?? janela.webkitSpeechRecognition ?? null;
}

function falhaDe(codigo: string) {
  if (codigo === "not-allowed" || codigo === "service-not-allowed") {
    return "Permita o microfone para ditar a pergunta.";
  }
  if (codigo === "audio-capture") {
    return "Não encontrei um microfone.";
  }
  if (codigo === "network") {
    return "A transcrição não concluiu. Tente de novo.";
  }
  return "Não consegui transcrever o áudio.";
}

export function useDitado(onTexto: (texto: string) => void, onFalha: (mensagem: string) => void) {
  const [ouvindo, setOuvindo] = useState(false);
  const recRef = useRef<Reconhecimento | null>(null);
  const baseRef = useRef("");
  const querer = useRef(false);
  const textoRef = useRef(onTexto);
  const falhaRef = useRef(onFalha);
  textoRef.current = onTexto;
  falhaRef.current = onFalha;

  const parar = useCallback(() => {
    querer.current = false;
    recRef.current?.stop();
    setOuvindo(false);
  }, []);

  const comecar = useCallback((base: string) => {
    const Ctor = construtorDeFala();
    if (!Ctor) {
      falhaRef.current("Este navegador não transcreve áudio.");
      return;
    }
    const anterior = recRef.current;
    if (anterior) {
      anterior.onend = null;
      anterior.onerror = null;
      anterior.onresult = null;
      anterior.abort();
    }
    querer.current = true;
    baseRef.current = base.trim();
    const rec = new Ctor();
    rec.lang = "pt-BR";
    rec.continuous = true;
    rec.interimResults = true;
    rec.onresult = (event) => {
      let dito = "";
      for (let i = 0; i < event.results.length; i += 1) {
        dito += event.results[i][0].transcript;
      }
      const prefixo = baseRef.current;
      const texto = [prefixo, dito.trim()].filter(Boolean).join(" ").slice(0, 2000);
      textoRef.current(texto);
      if (texto.length >= 2000) {
        querer.current = false;
        rec.stop();
      }
    };
    rec.onerror = (event) => {
      if (event.error === "aborted" || event.error === "no-speech") {
        return;
      }
      querer.current = false;
      setOuvindo(false);
      falhaRef.current(falhaDe(event.error));
    };
    rec.onend = () => {
      if (!querer.current) {
        setOuvindo(false);
        return;
      }
      window.setTimeout(() => {
        if (!querer.current) {
          return;
        }
        try {
          rec.start();
        } catch {
          querer.current = false;
          setOuvindo(false);
        }
      }, 250);
    };
    recRef.current = rec;
    try {
      rec.start();
      setOuvindo(true);
    } catch {
      querer.current = false;
      falhaRef.current("Não consegui abrir o microfone.");
    }
  }, []);

  useEffect(() => {
    return () => {
      querer.current = false;
      recRef.current?.abort();
    };
  }, []);

  return { ouvindo, comecar, parar };
}
