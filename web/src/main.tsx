import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import { acompanharSistema } from "./modo";
import "./styles.css";

acompanharSistema();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
