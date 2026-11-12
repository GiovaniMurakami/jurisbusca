import { useEffect, useState } from "react";
import { ShimmerText } from "@/components/shimmer-text";
import { Spinner } from "@/components/spinner";
import { Retrato } from "./brand";
import { api } from "./api";

type Etapa = { texto: string; quando: number };

const INTERVALO = 1500;

export function Andamento({
  conversa,
  envio,
  tribunal,
  onCancelar,
}: {
  conversa: string;
  envio: string;
  tribunal: string;
  onCancelar: () => void;
}) {
  const [etapas, setEtapas] = useState<Etapa[]>([]);
  const [inicio] = useState(() => Date.now());
  const [agora, setAgora] = useState(() => Date.now());

  useEffect(() => {
    const relogio = window.setInterval(() => setAgora(Date.now()), 1000);
    return () => window.clearInterval(relogio);
  }, []);

  useEffect(() => {
    if (!conversa || !envio) {
      return;
    }
    let vivo = true;
    let espera = 0;
    const ler = async () => {
      try {
        const lido = await api<{ etapas: Etapa[] }>(
          `/conversations/${conversa}/andamento?envio=${encodeURIComponent(envio)}`,
        );
        if (vivo && lido.etapas.length) {
          setEtapas(lido.etapas);
        }
      } catch {
        // O andamento é um extra: sem ele, a espera continua com o texto padrão.
      }
      if (vivo) {
        espera = window.setTimeout(ler, INTERVALO);
      }
    };
    espera = window.setTimeout(ler, 700);
    return () => {
      vivo = false;
      window.clearTimeout(espera);
    };
  }, [conversa, envio]);

  const segundos = Math.max(0, Math.floor((agora - inicio) / 1000));
  const primeira = etapas[0]?.quando ?? 0;
  const atual = etapas.length ? etapas[etapas.length - 1].texto : `Consultando o ${tribunal || "TJSP"}`;

  return (
    <div className="fala">
      <Retrato girando />
      <div className="espera andamento" role="status" aria-live="polite">
        {etapas.length > 1 ? (
          <ol className="andamento-etapas">
            {etapas.slice(0, -1).map((etapa) => (
              <li key={`${etapa.quando}-${etapa.texto}`}>
                <span>{etapa.texto}</span>
                <span className="andamento-tempo">{((etapa.quando - primeira) / 1000).toFixed(1)}s</span>
              </li>
            ))}
          </ol>
        ) : null}
        <div className="andamento-atual">
          <Spinner size="sm" className="text-primary" />
          <ShimmerText duration={1.2} delay={0}>{atual}</ShimmerText>
          <span className="andamento-tempo" aria-label={`${segundos} segundos`}>{segundos}s</span>
        </div>
        <button type="button" className="andamento-cancelar" onClick={onCancelar}>
          Cancelar
        </button>
      </div>
    </div>
  );
}
