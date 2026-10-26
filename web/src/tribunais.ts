const CHAVE = "jurisbusca-tribunal";
const ANTERIOR = "assessor-tribunal";
const CHAVE_TJ = "jurisbusca-tribunal-tj";
const CHAVE_TRT = "jurisbusca-tribunal-trt";

export type Ramo = "tj" | "trt";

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
  { codigo: "TRT1", nome: "TRT-1 · Rio de Janeiro", pronto: true },
  { codigo: "TRT2", nome: "TRT-2 · São Paulo", pronto: true },
  { codigo: "TRT3", nome: "TRT-3 · Minas Gerais", pronto: true },
  { codigo: "TRT4", nome: "TRT-4 · Rio Grande do Sul", pronto: true },
  { codigo: "TRT5", nome: "TRT-5 · Bahia", pronto: true },
  { codigo: "TRT6", nome: "TRT-6 · Pernambuco", pronto: true },
  { codigo: "TRT7", nome: "TRT-7 · Ceará", pronto: true },
  { codigo: "TRT8", nome: "TRT-8 · Pará e Amapá", pronto: true },
  { codigo: "TRT9", nome: "TRT-9 · Paraná", pronto: true },
  { codigo: "TRT10", nome: "TRT-10 · Distrito Federal e Tocantins", pronto: true },
  { codigo: "TRT11", nome: "TRT-11 · Amazonas e Roraima", pronto: true },
  { codigo: "TRT12", nome: "TRT-12 · Santa Catarina", pronto: true },
  { codigo: "TRT13", nome: "TRT-13 · Paraíba", pronto: true },
  { codigo: "TRT14", nome: "TRT-14 · Rondônia e Acre", pronto: true },
  { codigo: "TRT15", nome: "TRT-15 · Campinas", pronto: true },
  { codigo: "TRT16", nome: "TRT-16 · Maranhão", pronto: true },
  { codigo: "TRT17", nome: "TRT-17 · Espírito Santo", pronto: true },
  { codigo: "TRT18", nome: "TRT-18 · Goiás", pronto: true },
  { codigo: "TRT19", nome: "TRT-19 · Alagoas", pronto: true },
  { codigo: "TRT20", nome: "TRT-20 · Sergipe", pronto: true },
  { codigo: "TRT21", nome: "TRT-21 · Rio Grande do Norte", pronto: true },
  { codigo: "TRT22", nome: "TRT-22 · Piauí", pronto: true },
  { codigo: "TRT23", nome: "TRT-23 · Mato Grosso", pronto: true },
  { codigo: "TRT24", nome: "TRT-24 · Mato Grosso do Sul", pronto: true },
] as const;

export type CodigoTribunal = (typeof TRIBUNAIS)[number]["codigo"];

export function ramoTribunal(codigo: string): Ramo {
  return codigo.startsWith("TRT") ? "trt" : "tj";
}

export function tribunalSalvo(): CodigoTribunal {
  try {
    const salvo = localStorage.getItem(CHAVE) ?? localStorage.getItem(ANTERIOR);
    if (salvo && localStorage.getItem(CHAVE) !== salvo) {
      localStorage.setItem(CHAVE, salvo);
    }
    const item = TRIBUNAIS.find((entrada) => entrada.codigo === salvo);
    if (item?.pronto) {
      gravar(item.codigo);
      return item.codigo;
    }
  } catch {
    // A preferência fica só nesta visita se o navegador recusar o armazenamento.
  }
  return "TJSP";
}

export function definirTribunal(codigo: CodigoTribunal) {
  try {
    gravar(codigo);
  } catch {
    // A preferência fica só nesta visita se o navegador recusar o armazenamento.
  }
}

export function ultimoDoRamo(ramo: Ramo): CodigoTribunal {
  try {
    const salvo = localStorage.getItem(ramo === "trt" ? CHAVE_TRT : CHAVE_TJ);
    const item = TRIBUNAIS.find((entrada) => entrada.codigo === salvo);
    if (item?.pronto && ramoTribunal(item.codigo) === ramo) {
      return item.codigo;
    }
  } catch {
    // A preferência fica só nesta visita se o navegador recusar o armazenamento.
  }
  return ramo === "trt" ? "TRT15" : "TJSP";
}

function gravar(codigo: CodigoTribunal) {
  localStorage.setItem(CHAVE, codigo);
  localStorage.setItem(ramoTribunal(codigo) === "trt" ? CHAVE_TRT : CHAVE_TJ, codigo);
}

export function nomeTribunal(codigo: string): string {
  return TRIBUNAIS.find((item) => item.codigo === codigo)?.nome ?? codigo;
}
