"""Cartões de decisão para hosts com MCP Apps (Claude, ChatGPT e outros).

O host desenha este HTML num iframe isolado e entrega o resultado da ferramenta por
postMessage. Sem MCP Apps, o host ignora o recurso e mostra o texto da ferramenta.
O pacote da função copia só arquivos .py, por isso o HTML fica aqui.
"""

URI = "ui://jurisbusca/decisoes.html"
MIME = "text/html;profile=mcp-app"
VERSAO_DO_PROTOCOLO = "2026-01-26"

RECURSO = {
    "uri": URI,
    "name": "decisoes",
    "title": "Decisões do JurisBusca",
    "description": "Cartões com processo, classe, relator, órgão, data, ementa e link de cada decisão.",
    "mimeType": MIME,
}

HTML = r"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Decisões</title>
<style>
:root {
  color-scheme: light dark;
  --fundo: var(--color-background-primary, #ffffff);
  --cartao: var(--color-background-secondary, #f6f7f9);
  --texto: var(--color-text-primary, #16181d);
  --suave: var(--color-text-secondary, #5d6470);
  --borda: var(--color-border-primary, rgba(0, 0, 0, 0.1));
  --acento: #007aff;
  --ok: #1f8a4c;
  --alerta: #b26a00;
  --raio: var(--border-radius-md, 12px);
  font-family: var(--font-sans, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif);
}
:root[data-tema="escuro"] {
  --fundo: var(--color-background-primary, #1c1d21);
  --cartao: var(--color-background-secondary, #26282d);
  --texto: var(--color-text-primary, #f2f3f5);
  --suave: var(--color-text-secondary, #a2a8b3);
  --borda: var(--color-border-primary, rgba(255, 255, 255, 0.12));
  --acento: #4da3ff;
  --ok: #4cc27f;
  --alerta: #f0a83a;
}
* { box-sizing: border-box; }
html, body { margin: 0; background: transparent; color: var(--texto); }
body { padding: 4px 2px 8px; font-size: 14px; line-height: 1.45; }
.cabeca { margin: 0 0 10px; color: var(--suave); font-size: 13px; }
.cabeca strong { color: var(--texto); }
.lista { display: grid; gap: 10px; margin: 0; padding: 0; list-style: none; }
.cartao { padding: 12px 14px; border: 1px solid var(--borda); border-radius: var(--raio); background: var(--cartao); }
.topo { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 10px; }
.processo { font-weight: 650; font-variant-numeric: tabular-nums; }
.selo { display: inline-flex; align-items: center; gap: 4px; padding: 1px 8px; border-radius: 999px; font-size: 12px; font-weight: 600; }
.selo.ok { color: var(--ok); background: color-mix(in srgb, var(--ok) 14%, transparent); }
.selo.alerta { color: var(--alerta); background: color-mix(in srgb, var(--alerta) 16%, transparent); }
.meta { margin: 4px 0 0; color: var(--suave); font-size: 13px; }
.ementa { margin: 8px 0 0; white-space: pre-wrap; display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 5; overflow: hidden; }
.ementa.inteira { display: block; -webkit-line-clamp: unset; }
.acoes { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
button { font: inherit; font-size: 13px; padding: 5px 12px; border-radius: 999px; border: 1px solid var(--borda); background: var(--fundo); color: var(--texto); cursor: pointer; }
button.principal { background: var(--acento); border-color: var(--acento); color: #fff; }
button:focus-visible { outline: 2px solid var(--acento); outline-offset: 2px; }
.vazio { color: var(--suave); }
.aviso { margin: 10px 0 0; color: var(--suave); font-size: 12px; }
</style>
</head>
<body>
<p class="cabeca" id="cabeca">Consultando o tribunal…</p>
<ul class="lista" id="lista"></ul>
<p class="aviso">Pesquisa do que o tribunal publicou. Não é parecer jurídico.</p>
<script>
(function () {
  "use strict";
  var proximo = 1;
  var pendentes = {};
  var RAMOS = { TJAC: "01", TJAL: "02", TJAM: "04", TJBA: "05", TJDFT: "07", TJES: "08", TJMS: "12", TJPA: "14", TJSC: "24", TJSP: "26" };

  function enviar(mensagem) { window.parent.postMessage(mensagem, "*"); }
  function pedir(metodo, params) {
    var id = proximo++;
    enviar({ jsonrpc: "2.0", id: id, method: metodo, params: params || {} });
    return new Promise(function (resolver, rejeitar) {
      pendentes[id] = { resolver: resolver, rejeitar: rejeitar };
    });
  }
  function avisar(metodo, params) { enviar({ jsonrpc: "2.0", method: metodo, params: params || {} }); }

  function aplicarContexto(contexto) {
    if (!contexto) return;
    if (contexto.theme) document.documentElement.dataset.tema = contexto.theme === "dark" ? "escuro" : "claro";
    var variaveis = contexto.styles && contexto.styles.variables;
    if (variaveis) {
      Object.keys(variaveis).forEach(function (nome) {
        if (variaveis[nome]) document.documentElement.style.setProperty(nome, variaveis[nome]);
      });
    }
  }

  function mod97(digitos) {
    var resto = 0;
    for (var i = 0; i < digitos.length; i++) resto = (resto * 10 + Number(digitos[i])) % 97;
    return resto;
  }
  function ramoEsperado(tribunal) {
    var trt = /^TRT(\d{1,2})$/.exec(tribunal);
    if (trt) return { j: "5", tr: ("0" + trt[1]).slice(-2) };
    if (RAMOS[tribunal]) return { j: "8", tr: RAMOS[tribunal] };
    return null;
  }
  function hostConfere(link, tribunal) {
    try {
      var host = new URL(link).hostname.toLowerCase();
      var sigla = tribunal.toLowerCase() + ".jus.br";
      if (host === sigla || host.slice(-sigla.length - 1) === "." + sigla) return true;
      return /^TRT/.test(tribunal) && host.slice(-"jt.jus.br".length) === "jt.jus.br";
    } catch (erro) { return false; }
  }
  function conferir(decisao, tribunal) {
    var m = /^(\d{7})-(\d{2})\.(\d{4})\.(\d)\.(\d{2})\.(\d{4})$/.exec((decisao.processo || "").trim());
    if (!m) return null;
    if (98 - mod97(m[1] + m[3] + m[4] + m[5] + m[6] + "00") !== Number(m[2])) {
      return { ok: false, motivo: "O dígito verificador do número não confere." };
    }
    var ramo = ramoEsperado(tribunal);
    if (ramo && (ramo.j !== m[4] || ramo.tr !== m[5])) {
      return { ok: false, motivo: "O número não é do " + tribunal + "." };
    }
    if (decisao.link && !hostConfere(decisao.link, tribunal)) {
      return { ok: false, motivo: "O link não fica no site do " + tribunal + "." };
    }
    return { ok: true, motivo: "Número CNJ válido, do " + tribunal + ", com link no site do tribunal." };
  }

  function citacao(decisao, tribunal) {
    var partes = [tribunal + ", " + [decisao.classe, decisao.processo].filter(Boolean).join(" ")];
    if (decisao.relator) partes.push("Rel. " + decisao.relator);
    if (decisao.orgao_julgador) partes.push(decisao.orgao_julgador);
    if (decisao.data_julgamento) partes.push("j. " + decisao.data_julgamento);
    var texto = partes.join(", ") + ".";
    if (decisao.ementa) texto += "\n\nEmenta: " + decisao.ementa;
    if (decisao.link) texto += "\n\nDisponível em: " + decisao.link;
    return texto;
  }
  function copiar(texto) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(texto).catch(function () { return copiarAntigo(texto); });
    }
    return copiarAntigo(texto);
  }
  function copiarAntigo(texto) {
    var area = document.createElement("textarea");
    area.value = texto;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    var ok = document.execCommand("copy");
    area.remove();
    return ok ? Promise.resolve() : Promise.reject(new Error("copiar"));
  }
  function abrir(url) {
    pedir("ui/open-link", { url: url }).catch(function () { window.open(url, "_blank", "noopener"); });
  }

  function el(tag, classe, texto) {
    var no = document.createElement(tag);
    if (classe) no.className = classe;
    if (texto) no.textContent = texto;
    return no;
  }
  function milhar(numero) { return Number(numero).toLocaleString("pt-BR"); }

  function desenhar(dados) {
    var cabeca = document.getElementById("cabeca");
    var lista = document.getElementById("lista");
    lista.textContent = "";
    var decisoes = (dados && dados.decisoes) || [];
    var tribunal = (dados && dados.tribunal) || "TJSP";
    if (!decisoes.length) {
      cabeca.textContent = "";
      cabeca.appendChild(el("span", "vazio", "A consulta não trouxe decisões para mostrar em cartões."));
      return;
    }
    cabeca.textContent = "";
    var total = typeof dados.total === "number" ? dados.total : decisoes.length;
    cabeca.appendChild(el("strong", "", milhar(total) + (total === 1 ? " julgado" : " julgados")));
    var detalhes = " no " + tribunal;
    if (dados.ementa) detalhes += " · " + dados.ementa;
    if (dados.pagina > 1) detalhes += " · página " + dados.pagina;
    if (total > decisoes.length) detalhes += " · " + decisoes.length + " nesta página";
    cabeca.appendChild(document.createTextNode(detalhes));
    decisoes.forEach(function (decisao) {
      var cartao = el("li", "cartao");
      var topo = el("div", "topo");
      topo.appendChild(el("span", "processo", decisao.processo));
      var conferida = conferir(decisao, tribunal);
      if (conferida) {
        var selo = el("span", "selo " + (conferida.ok ? "ok" : "alerta"), conferida.ok ? "✓ Conferida" : "Conferir");
        selo.title = conferida.motivo;
        topo.appendChild(selo);
      }
      cartao.appendChild(topo);
      var meta = [decisao.classe, decisao.orgao_julgador, decisao.data_julgamento].filter(Boolean).join(" · ");
      if (meta) cartao.appendChild(el("p", "meta", meta));
      if (decisao.relator) cartao.appendChild(el("p", "meta", "Relator: " + decisao.relator));
      var ementa = null;
      if (decisao.ementa) {
        ementa = el("p", "ementa", decisao.ementa);
        cartao.appendChild(ementa);
      }
      var acoes = el("div", "acoes");
      if (decisao.link) {
        var abrirBotao = el("button", "principal", "Abrir acórdão");
        abrirBotao.type = "button";
        abrirBotao.addEventListener("click", function () { abrir(decisao.link); });
        acoes.appendChild(abrirBotao);
      }
      var copiarBotao = el("button", "", "Copiar citação");
      copiarBotao.type = "button";
      copiarBotao.addEventListener("click", function () {
        copiar(citacao(decisao, tribunal)).then(function () {
          copiarBotao.textContent = "Citação copiada";
          setTimeout(function () { copiarBotao.textContent = "Copiar citação"; }, 1800);
        }, function () { copiarBotao.textContent = "Não foi possível copiar"; });
      });
      acoes.appendChild(copiarBotao);
      if (ementa && decisao.ementa.length > 360) {
        var ler = el("button", "", "Ler ementa inteira");
        ler.type = "button";
        ler.setAttribute("aria-expanded", "false");
        ler.addEventListener("click", function () {
          var aberta = ementa.classList.toggle("inteira");
          ler.textContent = aberta ? "Recolher ementa" : "Ler ementa inteira";
          ler.setAttribute("aria-expanded", String(aberta));
        });
        acoes.appendChild(ler);
      }
      cartao.appendChild(acoes);
      lista.appendChild(cartao);
    });
  }

  window.addEventListener("message", function (evento) {
    if (evento.source !== window.parent) return;
    var mensagem = evento.data;
    if (!mensagem || mensagem.jsonrpc !== "2.0") return;
    if (mensagem.id !== undefined && pendentes[mensagem.id] && !mensagem.method) {
      var pendente = pendentes[mensagem.id];
      delete pendentes[mensagem.id];
      if (mensagem.error) pendente.rejeitar(mensagem.error);
      else pendente.resolver(mensagem.result);
      return;
    }
    if (mensagem.method === "ui/notifications/tool-result") {
      var resultado = mensagem.params || {};
      desenhar(resultado.structuredContent || null);
    } else if (mensagem.method === "ui/notifications/tool-input") {
      var argumentos = (mensagem.params && mensagem.params.arguments) || {};
      document.getElementById("cabeca").textContent = "Consultando o " + (argumentos.tribunal || "TJSP") + "…";
    } else if (mensagem.method === "ui/notifications/host-context-changed") {
      aplicarContexto(mensagem.params);
    } else if (mensagem.id !== undefined && mensagem.method) {
      enviar({ jsonrpc: "2.0", id: mensagem.id, result: {} });
    }
  });

  function lerOpenai() {
    var openai = window.openai;
    if (!openai) return;
    if (openai.theme) aplicarContexto({ theme: openai.theme });
    if (openai.toolOutput) desenhar(openai.toolOutput);
  }
  window.addEventListener("openai:set_globals", lerOpenai);
  lerOpenai();

  var ultimaAltura = 0;
  function medir() {
    var altura = Math.ceil(document.documentElement.getBoundingClientRect().height);
    if (altura === ultimaAltura) return;
    ultimaAltura = altura;
    avisar("ui/notifications/size-changed", { width: Math.ceil(document.documentElement.scrollWidth), height: altura });
  }
  if (window.ResizeObserver) new ResizeObserver(medir).observe(document.documentElement);

  pedir("ui/initialize", {
    appCapabilities: { availableDisplayModes: ["inline"] },
    clientInfo: { name: "jurisbusca-decisoes", version: "1.0.0" },
    protocolVersion: "__VERSAO__"
  }).then(function (resposta) {
    aplicarContexto(resposta && resposta.hostContext);
    avisar("ui/notifications/initialized");
    medir();
  }, function () { medir(); });
})();
</script>
</body>
</html>
""".replace("__VERSAO__", VERSAO_DO_PROTOCOLO)
