import type { Conversa, ConversaAberta } from "../api";
import type { Comando } from "../Comandos";
import { aplicarTema, seguirSistema, temaAtual, temaGuardado } from "../modo";
import { nomeTribunal, ramoTribunal, TRIBUNAIS, type CodigoTribunal } from "../tribunais";

type Contexto = {
  aberta: ConversaAberta | null;
  conversas: Conversa[];
  arquivadas: boolean;
  tribunal: CodigoTribunal;
  ouvindo: boolean;
  novaConversa: () => void;
  focarPergunta: () => void;
  anexar: () => void;
  ditar: () => void;
  compartilhar: (id: string) => void;
  exportar: (formato: "md" | "doc") => void;
  mudarArquivo: (id: string) => void;
  apagar: (id: string) => void;
  escolherTribunal: (codigo: CodigoTribunal) => void;
  abrir: (id: string) => void;
  mostrarLista: (arquivada: boolean) => void;
  abrirPlano: () => void;
  abrirFeedback: () => void;
  sair: () => void;
};

/** Os comandos do ⌘K na aplicação: conversa, a conversa aberta, pesquisa, preferências e conta. */
export function comandosDoWorkspace(c: Contexto): Comando[] {
  const temaEscolhido = temaGuardado();
  return [
    { id: "nova", grupo: "Conversa", rotulo: "Nova conversa", icone: "mais", atalho: "mod+shift+o", fazer: c.novaConversa },
    { id: "pergunta", grupo: "Conversa", rotulo: "Escrever a pergunta", icone: "mensagem", atalho: "/", fazer: c.focarPergunta },
    { id: "anexar", grupo: "Conversa", rotulo: "Anexar petição", icone: "clipe", palavras: "arquivo pdf txt", fazer: c.anexar },
    {
      id: "ditar",
      grupo: "Conversa",
      rotulo: c.ouvindo ? "Parar o ditado" : "Ditar a pergunta",
      icone: "microfone",
      palavras: "voz microfone",
      fazer: c.ditar,
    },
    ...(c.aberta ? daConversaAberta(c, c.aberta.id) : []),
    {
      id: "tribunal",
      grupo: "Pesquisa",
      rotulo: `Tribunal · ${nomeTribunal(c.tribunal)}`,
      icone: "busca",
      palavras: "corte tj trt",
      sub: TRIBUNAIS.filter((item) => item.pronto).map((item) => ({
        id: `tribunal-${item.codigo}`,
        grupo: ramoTribunal(item.codigo) === "trt" ? "Tribunais do trabalho" : "Tribunais de justiça",
        rotulo: item.nome,
        palavras: item.codigo,
        marcado: item.codigo === c.tribunal,
        fazer: () => c.escolherTribunal(item.codigo),
      })),
    },
    {
      id: "abrir",
      grupo: "Pesquisa",
      rotulo: "Abrir conversa",
      icone: "mensagem",
      palavras: "historico",
      sub: c.conversas.map((conversa) => ({
        id: `conversa-${conversa.id}`,
        grupo: c.arquivadas ? "Arquivadas" : "Conversas",
        rotulo: conversa.titulo,
        palavras: conversa.previa,
        marcado: c.aberta?.id === conversa.id,
        fazer: () => c.abrir(conversa.id),
      })),
    },
    {
      id: "lista",
      grupo: "Pesquisa",
      rotulo: c.arquivadas ? "Ver as conversas" : "Ver as arquivadas",
      icone: c.arquivadas ? "mensagem" : "arquivo",
      fazer: () => c.mostrarLista(!c.arquivadas),
    },
    {
      id: "aparencia",
      grupo: "Preferências",
      rotulo: "Aparência",
      icone: temaAtual() === "escuro" ? "lua" : "sol",
      palavras: "tema modo claro escuro",
      sub: [
        { id: "tema-claro", grupo: "Aparência", rotulo: "Claro", marcado: temaEscolhido === "claro", fazer: () => aplicarTema("claro", true) },
        { id: "tema-escuro", grupo: "Aparência", rotulo: "Escuro", marcado: temaEscolhido === "escuro", fazer: () => aplicarTema("escuro", true) },
        { id: "tema-sistema", grupo: "Aparência", rotulo: "Igual ao sistema", marcado: temaEscolhido === null, fazer: seguirSistema },
      ],
    },
    { id: "plano", grupo: "Conta", rotulo: "Gerenciar plano", icone: "pessoa", fazer: c.abrirPlano },
    {
      id: "feedback",
      grupo: "Conta",
      rotulo: "Enviar feedback ou pedir tribunal",
      icone: "mensagem",
      palavras: "duvida sugestao faltou corte problema suporte",
      fazer: c.abrirFeedback,
    },
    {
      id: "conectar",
      grupo: "Conta",
      rotulo: "Conectar uma IA",
      icone: "externo",
      palavras: "mcp claude cursor",
      fazer: () => window.location.assign("/mcp"),
    },
    { id: "sair", grupo: "Conta", rotulo: "Sair", icone: "sair", fazer: c.sair },
  ];
}

function daConversaAberta(c: Contexto, id: string): Comando[] {
  return [
    { id: "compartilhar", grupo: "Esta conversa", rotulo: "Copiar link de compartilhamento", icone: "compartilhar", fazer: () => c.compartilhar(id) },
    {
      id: "exportar-md",
      grupo: "Esta conversa",
      rotulo: "Exportar em Markdown",
      icone: "baixar",
      palavras: "baixar download md texto",
      fazer: () => c.exportar("md"),
    },
    {
      id: "exportar-doc",
      grupo: "Esta conversa",
      rotulo: "Exportar para o Word",
      icone: "documento",
      palavras: "baixar download doc docx word",
      fazer: () => c.exportar("doc"),
    },
    {
      id: "arquivar",
      grupo: "Esta conversa",
      rotulo: c.arquivadas ? "Restaurar esta conversa" : "Arquivar esta conversa",
      icone: c.arquivadas ? "restaurar" : "arquivo",
      fazer: () => c.mudarArquivo(id),
    },
    { id: "apagar", grupo: "Esta conversa", rotulo: "Apagar esta conversa", icone: "lixeira", palavras: "excluir remover", fazer: () => c.apagar(id) },
  ];
}
