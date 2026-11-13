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

export function baseDaApi(): string {
  if (typeof window !== "undefined") {
    const host = window.location.hostname;
    if (host === "homolog.jurisbusca.com.br") {
      return "https://homologapi.jurisbusca.com.br";
    }
    if (host === "jurisbusca.com.br" || host === "www.jurisbusca.com.br" || host === "dashboard.jurisbusca.com.br") {
      return "https://api.jurisbusca.com.br";
    }
  }
  const configurada = import.meta.env.VITE_API_BASE;
  if (configurada) {
    return configurada.replace(/\/$/, "");
  }
  return "/api";
}

export function enderecoDoMcp(): string {
  if (baseDaApi().includes("homolog")) {
    return "https://homologapi.jurisbusca.com.br/mcp";
  }
  return "https://api.jurisbusca.com.br/mcp";
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !headers.has("content-type")) {
    headers.set("content-type", "application/json");
  }
  const response = await fetch(`${baseDaApi()}${path}`, {
    ...init,
    headers,
    credentials: "include",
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
