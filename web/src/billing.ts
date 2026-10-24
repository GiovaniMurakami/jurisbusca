import { api } from "./api";

export type Assinatura = {
  id: string;
  nome: string;
  ilimitado: boolean;
  mensagens: number | null;
  usadas: number;
  ate: string;
};

export type Plano = {
  id: string;
  nome: string;
  preco: string;
  intervalo: string;
  ilimitado: boolean;
  mensagens: number | null;
};

export async function abrirCheckout(plano = "teste") {
  const payload = await api<{ url: string }>("/assinatura/checkout", {
    method: "POST",
    body: JSON.stringify({ plano, retorno: window.location.origin }),
  });
  window.location.assign(payload.url);
}
