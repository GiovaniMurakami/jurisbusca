import assert from "node:assert/strict";
import { prepararResposta } from "./src/formatAnswer.ts";

const criminal = "1532139-23.2023.8.26.0228";
const civel = "1145600-02.2025.8.26.0053";
const acidente = "1065104-76.2024.8.26.0002";
const link =
  "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=21087866&cdForo=0&casChecked=true";

const ementaCriminal = `APELAÇÃO CRIMINAL. DIREÇÃO DE VEÍCULO. 3. RECURSO IMPROVIDO. (TJSP; Apelação Criminal ${criminal}; Relator (a): Ana; Órgão Julgador: 14ª Câmara de Direito Criminal; Data do Julgamento: 23/10/2026)`;
const ementaCivel = `Apelação Cível. Direito Processual Civil. (TJSP; Apelação Cível ${civel}; Relator (a): Bruno; Órgão Julgador: 13ª Câmara de Direito Público; Data do Julgamento: 23/10/2026)`;
const ementaAcidente = `ACIDENTE DO TRABALHO. I. Caso em Exame 1. O autor. IV. Dispositivo. (TJSP; Apelação Cível ${acidente}; Relator (a): Caio; Órgão Julgador: 16ª Câmara de Direito Público; Data do Julgamento: 23/10/2026)`;

const quebrada = [
  "A busca retornou 12.763 decisões.",
  "",
  `Processo: ${criminal}`,
  "Ementa: APELAÇÃO CRIMINAL.",
  `Ementa: ${ementaAcidente.slice("ACIDENTE DO TRABALHO. ".length)}`,
  `Ementa: ${ementaCivel.slice("Apelação Cível. ".length)}`,
  `Ementa: ${ementaCriminal.slice("APELAÇÃO CRIMINAL. ".length)}`,
  `**Classe:** Apelação Criminal **Órgão Julgador:** 14ª Câmara de Direito Criminal **Data do Julgamento:** 23/10/2026 **Link:** [${link}](${link})`,
  "",
  `Processo: ${civel}`,
  "Ementa: Apelação Cível.",
  "Classe: Apelação Cível",
  "Órgão Julgador: 13ª Câmara de Direito Público",
  "Data do Julgamento: 23/10/2026",
  "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=2&cdForo=0&casChecked=true",
  "",
  `Processo: ${acidente}`,
  "Ementa: ACIDENTE DO TRABALHO.",
  "Ementa: I. Caso em Exame II. Questão em Discussão III. Razões de Decidir",
  "Classe: Apelação Cível",
  "",
  "Próximos passos",
  "Para refinar: 1. Período: informe uma data. 2. Classe: escolha uma classe.",
].join("\n");

const texto = prepararResposta(quebrada);
const linhas = texto.split("\n");

const criminalLinha = linhas.indexOf(`Processo: ${criminal}`);
const civelLinha = linhas.indexOf(`Processo: ${civel}`);
const acidenteLinha = linhas.indexOf(`Processo: ${acidente}`);

assert.ok(criminalLinha < civelLinha && civelLinha < acidenteLinha);
assert.equal(linhas[criminalLinha + 1], `Ementa: ${ementaCriminal}`);
assert.equal(linhas[civelLinha + 1], `Ementa: ${ementaCivel}`);
assert.equal(linhas[acidenteLinha + 1], `Ementa: ${ementaAcidente}`);
assert.equal(linhas.filter((linha) => linha.startsWith("Ementa:")).length, 3);
assert.equal(linhas[criminalLinha + 2], "**Classe:** Apelação Criminal");
assert.equal(linhas[criminalLinha + 3], "**Órgão Julgador:** 14ª Câmara de Direito Criminal");
assert.ok(linhas[criminalLinha + 5].includes(link));
assert.equal(linhas[civelLinha + 2], "Classe: Apelação Cível");
assert.equal(linhas[civelLinha + 3], "Órgão Julgador: 13ª Câmara de Direito Público");
assert.ok(texto.includes("1. Período: informe uma data."));
assert.ok(texto.includes("2. Classe: escolha uma classe."));
assert.ok(!texto.includes("Para reduzir o resultado:"));
assert.ok(!linhas.some((linha) => linha === "Ementa: APELAÇÃO CRIMINAL."));
assert.ok(!linhas.some((linha) => linha.includes("Caso em Exame II. Questão")));

const limpa = prepararResposta(texto);
assert.equal(limpa, texto);

console.log("formatAnswer ok");
