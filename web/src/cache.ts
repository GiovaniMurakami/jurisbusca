/**
 * Mostra a última cópia na hora e troca pela resposta nova quando ela chega.
 * A cópia fica na memória e na sessionStorage da aba: some ao fechar a aba e ao sair da conta.
 */

const PREFIXO = "jb-cache:";
const memoria = new Map<string, unknown>();
const emCurso = new Map<string, Promise<unknown>>();

export function lerCache<T>(chave: string): T | undefined {
  if (memoria.has(chave)) {
    return memoria.get(chave) as T;
  }
  try {
    const bruto = sessionStorage.getItem(PREFIXO + chave);
    if (bruto === null) {
      return undefined;
    }
    const valor = JSON.parse(bruto) as T;
    memoria.set(chave, valor);
    return valor;
  } catch {
    return undefined;
  }
}

export function gravarCache(chave: string, valor: unknown) {
  memoria.set(chave, valor);
  const texto = JSON.stringify(valor);
  try {
    sessionStorage.setItem(PREFIXO + chave, texto);
  } catch {
    // Sem espaço, as conversas guardadas saem primeiro. A memória continua com a cópia.
    esvaziarSessao((nome) => nome.includes(":conversa:") && nome !== PREFIXO + chave);
    try {
      sessionStorage.setItem(PREFIXO + chave, texto);
    } catch {
      // A aba segue só com a cópia da memória.
    }
  }
}

export function apagarCache(chave: string) {
  memoria.delete(chave);
  try {
    sessionStorage.removeItem(PREFIXO + chave);
  } catch {
    // Nada a apagar fora da memória.
  }
}

export function limparCache() {
  memoria.clear();
  emCurso.clear();
  esvaziarSessao(() => true);
}

/** Busca uma vez por chave, mesmo com vários pedidos ao mesmo tempo, e grava a resposta. */
export function revalidar<T>(chave: string, buscar: () => Promise<T>): Promise<T> {
  const andamento = emCurso.get(chave);
  if (andamento) {
    return andamento as Promise<T>;
  }
  const pedido = buscar()
    .then((valor) => {
      gravarCache(chave, valor);
      return valor;
    })
    .finally(() => emCurso.delete(chave));
  emCurso.set(chave, pedido);
  return pedido;
}

function esvaziarSessao(sai: (nome: string) => boolean) {
  try {
    const nomes: string[] = [];
    for (let indice = 0; indice < sessionStorage.length; indice += 1) {
      const nome = sessionStorage.key(indice);
      if (nome?.startsWith(PREFIXO) && sai(nome)) {
        nomes.push(nome);
      }
    }
    nomes.forEach((nome) => sessionStorage.removeItem(nome));
  } catch {
    // A sessionStorage pode estar bloqueada; a memória segue.
  }
}
