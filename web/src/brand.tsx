import { useState } from "react";
import { fundoBorrado } from "./blurhash";
import retrato from "./jurisbusca-144.jpg";

/** BlurHash do recorte de jurisbusca.jpg usado em jurisbusca-144.jpg, 4×4 componentes. */
const RETRATO_HASH = "UFOgE9M{%1~q~qxuD%M{9F%2?bRjtRRjV@ay";

export function Retrato({ grande = false, nome = false }: { grande?: boolean; nome?: boolean }) {
  const [pronto, setPronto] = useState(false);
  const lado = grande ? 72 : 36;
  return (
    <img
      className={`${grande ? "perfil grande" : "perfil"}${pronto ? " pronto" : ""}`}
      src={retrato}
      width={lado}
      height={lado}
      decoding="async"
      alt={nome ? "JurisBusca" : ""}
      style={pronto ? undefined : { backgroundImage: `url(${fundoBorrado(RETRATO_HASH)})` }}
      onLoad={() => setPronto(true)}
    />
  );
}

export function Mark() {
  return (
    <svg className="selo" viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="8" />
      <rect x="7" y="8" width="14" height="2" rx="1" />
      <rect x="7" y="13" width="18" height="2" rx="1" />
      <rect className="traco" x="7" y="18" width="11" height="2" rx="1" />
      <circle className="traco" cx="23" cy="23" r="2.2" />
    </svg>
  );
}

export function Wordmark() {
  return (
    <span className="assinatura">
      <Mark />
      <span>JurisBusca</span>
    </span>
  );
}
