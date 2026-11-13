export { Retrato } from "./retrato";

export function Mark() {
  return (
    <svg className="selo" viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="9" />
      <rect x="8.5" y="11" width="4.5" height="7" rx="2.25" />
      <rect x="19" y="11" width="4.5" height="7" rx="2.25" />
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
