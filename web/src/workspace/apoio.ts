import { ApiError, type Conversa, type ConversaAberta } from "../api";

/** Uma conversa tirada da lista, com o lugar dela, para o desfazer devolver. */
export type Retirada = { item: Conversa; indice: number; arquivada: boolean; aberta: ConversaAberta | null };

export function resumoDe(conversa: ConversaAberta): Conversa {
  return {
    id: conversa.id,
    titulo: conversa.titulo,
    previa: conversa.previa,
    atualizado: conversa.atualizado,
    arquivada: conversa.arquivada,
  };
}

export function chaveDaMensagem(index: number) {
  return `msg-${index}`;
}

export function consultaEmAndamento(tribunal: string): string {
  return `Consultando o ${tribunal || "TJSP"}. A primeira página volta nesta conversa.`;
}

export function mensagemDeFalha(error: unknown): string {
  if (error instanceof TypeError) {
    return "Não foi possível falar com o servidor. A mensagem foi mantida.";
  }
  if (error instanceof ApiError && error.status === 504) {
    return "A página esperou demais. Abra a conversa de novo antes de enviar outra vez. A mensagem foi mantida.";
  }
  if (error instanceof ApiError && error.status >= 500) {
    const base = error.message.trim() || "A consulta não foi concluída. Tente de novo em instantes.";
    if (/mensagem foi mantida/i.test(base)) {
      return base;
    }
    return `${base} A mensagem foi mantida.`;
  }
  if (error instanceof Error && error.message) {
    return error.message;
  }
  return "Não foi possível concluir.";
}

export function podeRepetir(texto: string): boolean {
  return /mensagem foi mantida/i.test(texto);
}

export function falhar(error: unknown, onUnauthorized: () => void, setErro: (value: string) => void) {
  if (error instanceof ApiError && error.status === 401) {
    onUnauthorized();
    return;
  }
  setErro(mensagemDeFalha(error));
}
