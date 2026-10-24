const CHAVE = "assessor-tribunal";

export const TRIBUNAIS = [
  { codigo: "TJSP", nome: "TJSP · São Paulo" },
  { codigo: "TJAC", nome: "TJAC · Acre" },
  { codigo: "TJAL", nome: "TJAL · Alagoas" },
  { codigo: "TJAM", nome: "TJAM · Amazonas" },
  { codigo: "TJAP", nome: "TJAP · Amapá" },
  { codigo: "TJBA", nome: "TJBA · Bahia" },
  { codigo: "TJCE", nome: "TJCE · Ceará" },
  { codigo: "TJDFT", nome: "TJDFT · Distrito Federal" },
  { codigo: "TJES", nome: "TJES · Espírito Santo" },
  { codigo: "TJGO", nome: "TJGO · Goiás" },
  { codigo: "TJMA", nome: "TJMA · Maranhão" },
  { codigo: "TJMG", nome: "TJMG · Minas Gerais" },
  { codigo: "TJMS", nome: "TJMS · Mato Grosso do Sul" },
  { codigo: "TJMT", nome: "TJMT · Mato Grosso" },
  { codigo: "TJPA", nome: "TJPA · Pará" },
  { codigo: "TJPB", nome: "TJPB · Paraíba" },
  { codigo: "TJPE", nome: "TJPE · Pernambuco" },
  { codigo: "TJPI", nome: "TJPI · Piauí" },
  { codigo: "TJPR", nome: "TJPR · Paraná" },
  { codigo: "TJRJ", nome: "TJRJ · Rio de Janeiro" },
  { codigo: "TJRN", nome: "TJRN · Rio Grande do Norte" },
  { codigo: "TJRO", nome: "TJRO · Rondônia" },
  { codigo: "TJRR", nome: "TJRR · Roraima" },
  { codigo: "TJRS", nome: "TJRS · Rio Grande do Sul" },
  { codigo: "TJSC", nome: "TJSC · Santa Catarina" },
  { codigo: "TJSE", nome: "TJSE · Sergipe" },
  { codigo: "TJTO", nome: "TJTO · Tocantins" },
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
