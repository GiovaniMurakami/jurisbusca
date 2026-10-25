import retrato from "./jurisbusca.jpg";

export function Retrato({ grande = false, nome = false }: { grande?: boolean; nome?: boolean }) {
  return <img className={grande ? "perfil grande" : "perfil"} src={retrato} alt={nome ? "JurisBusca" : ""} />;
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
