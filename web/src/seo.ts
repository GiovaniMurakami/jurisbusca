const ORIGEM = "https://www.jurisbusca.com.br";
const IMAGEM = `${ORIGEM}/og.png`;

const DESCRICAO =
  "Pesquise acórdãos de segundo grau no TJSP, em outros tribunais de justiça e nos TRTs. A resposta traz a ementa oficial e o link. Grátis para começar, sem cartão.";

type Pagina = {
  titulo: string;
  descricao: string;
  caminho: string;
  indexar: boolean;
};

export function aplicarSeo(path: string) {
  const pagina = descrever(path);
  const indexar = pagina.indexar && sitePublico();
  document.title = pagina.titulo;
  meta("name", "description", pagina.descricao);
  meta("name", "robots", indexar ? "index, follow" : "noindex, nofollow");
  meta("property", "og:title", pagina.titulo);
  meta("property", "og:description", pagina.descricao);
  meta("property", "og:url", `${ORIGEM}${pagina.caminho}`);
  meta("property", "og:image", IMAGEM);
  meta("property", "og:type", "website");
  meta("name", "twitter:card", "summary_large_image");
  meta("name", "twitter:title", pagina.titulo);
  meta("name", "twitter:description", pagina.descricao);
  meta("name", "twitter:image", IMAGEM);
  const atual = document.querySelector<HTMLLinkElement>('link[rel="canonical"]');
  if (!indexar) {
    atual?.remove();
    return;
  }
  const link = atual ?? document.head.appendChild(document.createElement("link"));
  link.rel = "canonical";
  link.href = `${ORIGEM}${pagina.caminho}`;
}

function sitePublico() {
  const host = window.location.hostname;
  return host === "jurisbusca.com.br" || host === "www.jurisbusca.com.br";
}

function descrever(path: string): Pagina {
  if (path === "/termos") {
    return {
      titulo: "Termos de uso — JurisBusca",
      descricao: "Termos de uso do JurisBusca: o que a pesquisa devolve, os planos Grátis, Entrada, Profissional e Escritório e o que a conta guarda.",
      caminho: "/termos",
      indexar: true,
    };
  }
  if (path === "/privacidade") {
    return {
      titulo: "Política de privacidade — JurisBusca",
      descricao: "Política de privacidade do JurisBusca: conta, conversas, quem recebe os dados, a medição de uso e a publicidade do Google AdSense.",
      caminho: "/privacidade",
      indexar: true,
    };
  }
  if (path === "/mcp") {
    return {
      titulo: "Conectar uma IA — JurisBusca",
      descricao: "Como conectar o JurisBusca no Claude, no Cursor, no VS Code e no Claude Code.",
      caminho: "/mcp",
      indexar: true,
    };
  }
  if (path === "/" || path === "") {
    return {
      titulo: "JurisBusca — Pesquise acórdãos de segundo grau.",
      descricao: DESCRICAO,
      caminho: "/",
      indexar: true,
    };
  }
  if (path === "/entrar") {
    return { titulo: "Entrar — JurisBusca", descricao: DESCRICAO, caminho: "/entrar", indexar: false };
  }
  if (path === "/painel") {
    return { titulo: "Painel — JurisBusca", descricao: DESCRICAO, caminho: "/painel", indexar: false };
  }
  if (path === "/app") {
    return { titulo: "Conversas — JurisBusca", descricao: DESCRICAO, caminho: "/app", indexar: false };
  }
  if (path.startsWith("/c/")) {
    return { titulo: "Conversa compartilhada — JurisBusca", descricao: DESCRICAO, caminho: path, indexar: false };
  }
  return { titulo: "JurisBusca", descricao: DESCRICAO, caminho: path || "/", indexar: false };
}

function meta(atributo: "name" | "property", chave: string, conteudo: string) {
  const seletor = `meta[${atributo}="${chave}"]`;
  const atual = document.head.querySelector<HTMLMetaElement>(seletor);
  const tag = atual ?? document.head.appendChild(document.createElement("meta"));
  tag.setAttribute(atributo, chave);
  tag.content = conteudo;
}
