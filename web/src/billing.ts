import { api } from "./api";

export type DoEscritorio = { papel: "titular" | "membro"; titular: string; usuarios: number };

export type Assinatura = {
  id: string;
  nome: string;
  preco: string;
  ilimitado: boolean;
  mensagens: number | null;
  usadas: number;
  ate: string;
  renova: boolean;
  gerenciavel?: boolean;
  mcp?: boolean;
  peticao?: boolean;
  gratuito?: boolean;
  escritorio?: DoEscritorio;
};

export type Plano = {
  id: string;
  nome: string;
  preco: string;
  centavos: number;
  intervalo: string;
  ilimitado: boolean;
  mensagens: number | null;
  por_usuario?: boolean;
  minimo_usuarios?: number;
  mcp?: boolean;
  peticao?: boolean;
  gratuito?: boolean;
  primeiroMesCentavos?: number;
  primeiroMesPreco?: string;
  descontoPrimeiroMes?: number;
};

export type Escritorio = {
  papel: "titular" | "membro";
  titular: string;
  usuarios?: number;
  vagas?: number;
  membros?: { email: string; desde: string }[];
  convites?: { email: string; enviado: string }[];
};

export type Consumo = {
  inicio: string;
  mensal: boolean;
  fim: string;
  usadas: number;
  mensagens: number | null;
  ilimitado: boolean;
  detalhadas: number;
  dias: { dia: string; total: number }[];
  origens: { pagina: number; ia: number };
  ritmo: { porDia: number; previstas: number; acabaEm?: string } | null;
  escritorio?:
    | { papel: "titular"; pessoas: { email: string; total: number; titular: boolean }[]; fora: number }
    | { papel: "membro"; voce: number };
};

/** O catálogo quando a API não responde: a página de planos não fica vazia. */
export const PLANOS_PADRAO: Plano[] = [
  { id: "gratis", nome: "Grátis", preco: "R$ 0,00", centavos: 0, intervalo: "mês", ilimitado: false, mensagens: 10, mcp: false, peticao: false, gratuito: true },
  {
    id: "entrada",
    nome: "Entrada",
    preco: "R$ 39,00",
    centavos: 3900,
    intervalo: "mês",
    ilimitado: false,
    mensagens: 100,
    mcp: true,
    peticao: false,
    primeiroMesCentavos: 390,
    primeiroMesPreco: "R$ 3,90",
    descontoPrimeiroMes: 90,
  },
  {
    id: "profissional",
    nome: "Profissional",
    preco: "R$ 99,00",
    centavos: 9900,
    intervalo: "mês",
    ilimitado: false,
    mensagens: 400,
    mcp: true,
    peticao: true,
    primeiroMesCentavos: 990,
    primeiroMesPreco: "R$ 9,90",
    descontoPrimeiroMes: 90,
  },
  {
    id: "escritorio",
    nome: "Escritório",
    preco: "R$ 89,00",
    centavos: 8900,
    intervalo: "mês",
    ilimitado: false,
    mensagens: 350,
    por_usuario: true,
    minimo_usuarios: 3,
    mcp: true,
    peticao: true,
    primeiroMesCentavos: 890,
    primeiroMesPreco: "R$ 8,90",
    descontoPrimeiroMes: 90,
  },
];

export const MAXIMO_USUARIOS = 50;

export async function abrirCheckout(plano: string, usuarios = 1) {
  const payload = await api<{ url: string }>("/assinatura/checkout", {
    method: "POST",
    body: JSON.stringify({ plano, usuarios, retorno: window.location.origin }),
  });
  window.location.assign(payload.url);
}

export async function alterarRenovacao(manter: boolean) {
  const payload = await api<{ assinatura: Assinatura }>("/assinatura/renovacao", {
    method: "POST",
    body: JSON.stringify({ manter }),
  });
  return payload.assinatura;
}

/** Na volta do checkout: o plano grátis vigente não faz a API consultar o Stripe sozinha. */
export async function sincronizarAssinatura() {
  return (await api<{ assinatura: Assinatura | null }>("/assinatura/sincronizar", { method: "POST" })).assinatura;
}

export async function lerConsumo() {
  return (await api<{ consumo: Consumo | null }>("/conta/consumo")).consumo;
}

export async function lerEscritorio() {
  return (await api<{ escritorio: Escritorio | null }>("/escritorio")).escritorio;
}

export async function convidar(email: string) {
  return (await api<{ escritorio: Escritorio | null }>("/escritorio/convites", { method: "POST", body: JSON.stringify({ email }) })).escritorio;
}

export async function removerDoEscritorio(email: string) {
  return (await api<{ escritorio: Escritorio | null }>("/escritorio/membros", { method: "DELETE", body: JSON.stringify({ email }) })).escritorio;
}

export async function alterarUsuarios(usuarios: number) {
  return api<{ assinatura: Assinatura; escritorio: Escritorio | null }>("/escritorio/usuarios", {
    method: "POST",
    body: JSON.stringify({ usuarios }),
  });
}

export async function sairDoEscritorio() {
  await api("/escritorio/sair", { method: "POST" });
}

const CONVITE = "jurisbusca-convite";

/** O convite fica guardado até a conta entrar; a confirmação do e-mail abre outra aba. */
export function guardarConvite(token: string) {
  localStorage.setItem(CONVITE, JSON.stringify({ token, ate: Date.now() + 7 * 24 * 60 * 60 * 1000 }));
}

export async function aceitarConvitePendente(): Promise<string | null> {
  const bruto = localStorage.getItem(CONVITE);
  if (!bruto) {
    return null;
  }
  localStorage.removeItem(CONVITE);
  const { token, ate } = JSON.parse(bruto) as { token: string; ate: number };
  if (!token || ate < Date.now()) {
    return null;
  }
  const payload = await api<{ titular: string }>("/escritorio/convite/aceitar", { method: "POST", body: JSON.stringify({ token }) });
  return payload.titular;
}
