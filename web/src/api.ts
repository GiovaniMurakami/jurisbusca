export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export type Conversa = {
  id: string;
  titulo: string;
  previa: string;
  atualizado: string;
  arquivada?: boolean;
};

export type Mensagem = {
  papel: "user" | "assistant";
  texto: string;
  quando: string;
  anexo?: boolean;
  tribunal?: string;
};

export type ConversaAberta = Conversa & { mensagens: Mensagem[] };

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !headers.has("content-type")) {
    headers.set("content-type", "application/json");
  }
  const base = import.meta.env.VITE_API_BASE || "/api";
  const response = await fetch(`${base}${path}`, {
    ...init,
    headers,
    credentials: "same-origin",
  });
  if (response.status === 204) {
    return {} as T;
  }
  const payload = (await response.json().catch(() => ({}))) as { erro?: string };
  if (!response.ok) {
    throw new ApiError(payload.erro || "Não foi possível concluir.", response.status);
  }
  return payload as T;
}
