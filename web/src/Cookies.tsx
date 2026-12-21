import { useEffect, useState } from "react";
import { AnimatedCheckbox } from "@/components/animated-checkbox";
import {
  EVENTO_COOKIES,
  gravarEAplicar,
  lerPreferencia,
  type PreferenciaCookies,
} from "./consentimento";

type Vista = "banner" | "personalizar" | "oculto";

export function Cookies() {
  const [vista, setVista] = useState<Vista>(() => (lerPreferencia() ? "oculto" : "banner"));
  const [medicao, setMedicao] = useState(false);
  const [publicidade, setPublicidade] = useState(false);

  useEffect(() => {
    function abrir() {
      const atual = lerPreferencia();
      setMedicao(atual?.medicao ?? false);
      setPublicidade(atual?.publicidade ?? false);
      setVista("personalizar");
    }
    window.addEventListener(EVENTO_COOKIES, abrir);
    return () => window.removeEventListener(EVENTO_COOKIES, abrir);
  }, []);

  function aceitar() {
    salvar({ medicao: true, publicidade: true });
  }

  function recusar() {
    salvar({ medicao: false, publicidade: false });
  }

  function salvar(escolha: Omit<PreferenciaCookies, "em">) {
    gravarEAplicar(escolha);
    setVista("oculto");
  }

  if (vista === "oculto") {
    return null;
  }

  return (
    <div
      className={vista === "banner" ? "cookies cookies-aviso" : "cookies"}
      role="dialog"
      aria-labelledby="cookies-titulo"
      aria-modal="false"
    >
      {vista === "banner" ? (
        <>
          <div className="cookies-texto">
            <strong id="cookies-titulo">Cookies</strong>
            <p>
              Usamos cookies necessários para a sessão. Medição (Google Tag Manager) e publicidade (AdSense) só com o
              seu aceite. Detalhes em{" "}
              <a href="/privacidade">Privacidade</a>.
            </p>
          </div>
          <div className="cookies-acoes">
            <button type="button" className="acao" onClick={aceitar}>
              Aceitar
            </button>
            <button type="button" className="secundario" onClick={recusar}>
              Recusar
            </button>
            <button
              type="button"
              className="texto"
              onClick={() => {
                setMedicao(false);
                setPublicidade(false);
                setVista("personalizar");
              }}
            >
              Personalizar
            </button>
          </div>
        </>
      ) : (
        <>
          <div className="cookies-texto">
            <strong id="cookies-titulo">Preferências de cookies</strong>
            <p>Necessários ficam ligados. Escolha medição e publicidade.</p>
          </div>
          <ul className="cookies-opcoes">
            <li className="cookies-necessario">
              <span className="cookies-marca" aria-hidden="true" />
              <span>
                Necessários
                <span className="cookies-dica">Sessão, tema e tribunal. Sempre ligados.</span>
              </span>
            </li>
            <li>
              <AnimatedCheckbox checked={medicao} strike={false} onCheckedChange={setMedicao}>
                Medição
                <span className="cookies-dica">Google Tag Manager mede o uso das páginas.</span>
              </AnimatedCheckbox>
            </li>
            <li>
              <AnimatedCheckbox checked={publicidade} strike={false} onCheckedChange={setPublicidade}>
                Publicidade
                <span className="cookies-dica">Google AdSense exibe e mede anúncios.</span>
              </AnimatedCheckbox>
            </li>
          </ul>
          <div className="cookies-acoes">
            <button type="button" className="acao" onClick={() => salvar({ medicao, publicidade })}>
              Salvar
            </button>
            <button
              type="button"
              className="secundario"
              onClick={() => setVista(lerPreferencia() ? "oculto" : "banner")}
            >
              Voltar
            </button>
          </div>
        </>
      )}
    </div>
  );
}
