const CHAVE = "jurisbusca-tribunal";
const ANTERIOR = "assessor-tribunal";

export const TRIBUNAIS = [
  { codigo: "TJSP", nome: "TJSP · São Paulo", pronto: true },
  { codigo: "TJAC", nome: "TJAC · Acre", pronto: true },
  { codigo: "TJAL", nome: "TJAL · Alagoas", pronto: true },
  { codigo: "TJAM", nome: "TJAM · Amazonas", pronto: true },
  { codigo: "TJAP", nome: "TJAP · Amapá", pronto: false },
  { codigo: "TJBA", nome: "TJBA · Bahia", pronto: true },
  { codigo: "TJCE", nome: "TJCE · Ceará", pronto: false },
  { codigo: "TJDFT", nome: "TJDFT · Distrito Federal", pronto: true },
  { codigo: "TJES", nome: "TJES · Espírito Santo", pronto: true },
  { codigo: "TJGO", nome: "TJGO · Goiás", pronto: false },
  { codigo: "TJMA", nome: "TJMA · Maranhão", pronto: false },
  { codigo: "TJMG", nome: "TJMG · Minas Gerais", pronto: false },
  { codigo: "TJMS", nome: "TJMS · Mato Grosso do Sul", pronto: true },
  { codigo: "TJMT", nome: "TJMT · Mato Grosso", pronto: false },
  { codigo: "TJPA", nome: "TJPA · Pará", pronto: true },
  { codigo: "TJPB", nome: "TJPB · Paraíba", pronto: false },
  { codigo: "TJPE", nome: "TJPE · Pernambuco", pronto: false },
  { codigo: "TJPI", nome: "TJPI · Piauí", pronto: false },
  { codigo: "TJPR", nome: "TJPR · Paraná", pronto: false },
  { codigo: "TJRJ", nome: "TJRJ · Rio de Janeiro", pronto: false },
  { codigo: "TJRN", nome: "TJRN · Rio Grande do Norte", pronto: false },
  { codigo: "TJRO", nome: "TJRO · Rondônia", pronto: false },
  { codigo: "TJRR", nome: "TJRR · Roraima", pronto: false },
  { codigo: "TJRS", nome: "TJRS · Rio Grande do Sul", pronto: false },
  { codigo: "TJSC", nome: "TJSC · Santa Catarina", pronto: true },
  { codigo: "TJSE", nome: "TJSE · Sergipe", pronto: false },
  { codigo: "TJTO", nome: "TJTO · Tocantins", pronto: false },
  { codigo: "TRT15", nome: "TRT-15 · Campinas", pronto: true },
] as const;

export type CodigoTribunal = (typeof TRIBUNAIS)[number]["codigo"];

export function tribunalSalvo(): CodigoTribunal {
  try {
    const salvo = localStorage.getItem(CHAVE) ?? localStorage.getItem(ANTERIOR);
    if (salvo && localStorage.getItem(CHAVE) !== salvo) {
      localStorage.setItem(CHAVE, salvo);
    }
    const item = TRIBUNAIS.find((entrada) => entrada.codigo === salvo);
    if (item?.pronto) {
      return item.codigo;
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
