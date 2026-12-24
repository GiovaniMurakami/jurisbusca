import { api } from "./api";

const CHAVE = "jurisbusca-cortesia";

/** O link de cortesia fica guardado até o cadastro; a pessoa pode navegar pelo site antes de criar a conta. */
export function guardarCortesia(token: string) {
  try {
    localStorage.setItem(CHAVE, JSON.stringify({ token: token.slice(0, 64), ate: Date.now() + 30 * 24 * 60 * 60 * 1000 }));
  } catch {
    /* localStorage pode estar bloqueado */
  }
}

export function cortesiaGuardada(): string {
  try {
    const bruto = localStorage.getItem(CHAVE);
    if (!bruto) {
      return "";
    }
    const { token, ate } = JSON.parse(bruto) as { token?: string; ate?: number };
    if (!token || !ate || ate < Date.now()) {
      localStorage.removeItem(CHAVE);
      return "";
    }
    return token;
  } catch {
    return "";
  }
}

export function esquecerCortesia() {
  try {
    localStorage.removeItem(CHAVE);
  } catch {
    /* localStorage pode estar bloqueado */
  }
}

/** Quantas mensagens o link dá. Link vencido ou esgotado sai da memória. */
export async function mensagensDaCortesia(token: string): Promise<number | null> {
  try {
    const lido = await api<{ mensagens: number }>(`/cortesia?token=${encodeURIComponent(token)}`);
    return lido.mensagens;
  } catch {
    esquecerCortesia();
    return null;
  }
}
