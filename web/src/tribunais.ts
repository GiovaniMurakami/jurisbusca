const CHAVE = "assessor-tribunal";

export const TRIBUNAIS = [
  { codigo: "TJSP", nome: "TJSP · São Paulo" },
  { codigo: "TJAC", nome: "TJAC · Acre" },
  { codigo: "TJAL", nome: "TJAL · Alagoas" },
  { codigo: "TJAM", nome: "TJAM · Amazonas" },
  { codigo: "TJMS", nome: "TJMS · Mato Grosso do Sul" },
  { codigo: "TRT15", nome: "TRT-15 · Campinas" },
] as const;

export type CodigoTribunal = (typeof TRIBUNAIS)[number]["codigo"];

export function tribunalSalvo(): CodigoTribunal {
  try {
    const salvo = localStorage.getItem(CHAVE);
    if (TRIBUNAIS.some((item) => item.codigo === salvo)) {
      return salvo as CodigoTribunal;
    }
  } catch {
    // A preferência fica só nesta visita se o navegador recusar o armazenamento.
  }
  return "TJSP";
}

export function definirTribunal(codigo: CodigoTribunal) {
  try {
    localStorage.setItem(CHAVE, codigo);
  } catch {
    // A preferência fica só nesta visita se o navegador recusar o armazenamento.
  }
}

export function nomeTribunal(codigo: string): string {
  return TRIBUNAIS.find((item) => item.codigo === codigo)?.nome ?? codigo;
}
