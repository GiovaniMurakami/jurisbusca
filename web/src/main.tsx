import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import { baseDaApi } from "./api";
import { acompanharSistema } from "./modo";
import "./styles.css";
import "./interacoes.css";

acompanharSistema();

// A primeira chamada à API, em outro domínio, já encontra a conexão aberta.
const api = baseDaApi();
if (api.startsWith("http")) {
  const conexao = document.createElement("link");
  conexao.rel = "preconnect";
  conexao.href = new URL(api).origin;
  conexao.crossOrigin = "use-credentials";
  document.head.appendChild(conexao);
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
