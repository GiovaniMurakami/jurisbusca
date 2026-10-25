import assert from "node:assert/strict";
import { acoesDaResposta, fraseDoPasso, partirDestaque, partirResposta, podeVerMais, prepararResposta, termosDaConsulta } from "./src/formatAnswer.ts";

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

const criminalLinha = linhas.indexOf(`1. Processo: ${criminal}`);
const civelLinha = linhas.indexOf(`2. Processo: ${civel}`);
const acidenteLinha = linhas.indexOf(`3. Processo: ${acidente}`);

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
assert.ok(texto.includes("Para refinar: 1. Período: informe uma data. 2. Classe: escolha uma classe."));
assert.ok(linhas.includes("Próximos passos"));
assert.ok(!linhas.some((linha) => linha === "Ementa: APELAÇÃO CRIMINAL."));
assert.ok(!linhas.some((linha) => linha.includes("Caso em Exame II. Questão")));

const limpa = prepararResposta(texto);
assert.equal(limpa, texto);

const tjac = "0701831-95.2024.8.01.0002";
const mostrada = [
  "**Resultados da busca no TJAC**",
  "",
  'A consulta retornou 19.940 julgados com a ementa contendo a expressão "direito civil".',
  "Segue o recorte com os primeiros 5 julgados:",
  "",
  `1. **Número do Processo:** ${tjac}`,
  `Ementa: em>CIVIL. PROCESSUAL CIVIL. AÇÃO REGRESSIVA. I. CASO EM EXAME O recurso cabe. (TJAC; Processo: ${tjac}; Órgão julgador: Segunda Câmara Cível; Data do julgamento: 20/10/2026)`,
  `Processo:${tjac};Órgão julgador: Segunda Câmara Cível;Data do julgamento: 20/10/2026) Cível 2ª Vara Cível`,
  "**Classe:** Apelação Cível",
  "**Órgão Julgador:** Segunda Câmara Cível",
  "**Data do Julgamento:** 20/10/2026",
  "Ementa:",
  "I. CASO EM EXAME",
  "",
  "Cível 2ª Vara Cível",
  "https://esaj.tjac.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=0&casChecked=true",
].join("\n");

const revista = prepararResposta(mostrada);
const linhasTjac = revista.split("\n");
assert.equal(linhasTjac.find((linha) => linha.includes(tjac) && /processo/i.test(linha)), `1. **Número do Processo:** ${tjac}`);
assert.equal(linhasTjac.filter((linha) => linha.startsWith("Ementa:")).length, 1);
const ementaTjac = linhasTjac.find((linha) => linha.startsWith("Ementa:")) ?? "";
assert.ok(ementaTjac.startsWith("Ementa: CIVIL. PROCESSUAL CIVIL."));
assert.ok(!ementaTjac.includes("em>"));
assert.ok(ementaTjac.includes("Cível 2ª Vara Cível"));
assert.ok(!linhasTjac.some((linha) => linha === "I. CASO EM EXAME"));
assert.ok(!linhasTjac.some((linha) => linha.startsWith("Processo:0701831")));
assert.equal(linhasTjac.filter((linha) => linha.startsWith("**Classe:**")).length, 1);
assert.equal(prepararResposta(revista), revista);

const primeiro = "0707781-88.2024.8.01.0001";
const segundo = "0703232-35.2024.8.01.0001";
const repetida = [
  "1. **Processo:** " + primeiro,
  "Ementa: ADMINISTRATIVO. PROCESSUAL CIVIL. (Relator (a): Ana; Comarca: Rio Branco;Número do",
  `Processo:${primeiro};Órgão julgador: Segunda Câmara Cível;Data do julgamento: 19/05/2026; Data de registro: 24/05/2026) Cível 5ª Vara Cível`,
  "Ementa: PROCESSUAL CIVIL. EMBARGOS DE DECLARAÇÃO. (Relator (a): Ana; Comarca: Rio Branco;Número do",
  `Processo:${primeiro};Órgão julgador: Segunda Câmara Cível;Data do julgamento: 16/09/2026; Data de registro: 24/09/2026) Cível 5ª Vara Cível`,
  "**Classe:** Apelação Cível",
  "**Órgão julgador:** Segunda Câmara Cível",
  "**Data do julgamento:** 16/09/2026",
  "1. **Processo:** " + segundo,
  "Ementa: DIREITO ADMINISTRATIVO E PROCESSUAL CIVIL.",
  "**Classe:** Apelação Cível",
  "**Data do julgamento:** 08/09/2026",
].join("\n");
const seguida = prepararResposta(repetida);
const linhasSeguidas = seguida.split("\n");
assert.ok(linhasSeguidas.some((linha) => linha.startsWith(`1. **Processo:** ${primeiro}`)));
assert.ok(linhasSeguidas.some((linha) => linha.startsWith(`2. **Processo:** ${segundo}`)));
assert.equal(linhasSeguidas.filter((linha) => linha.startsWith("Ementa:") && linha.includes(primeiro)).length, 2);
assert.ok(!linhasSeguidas.some((linha) => linha.startsWith(`Processo:${primeiro}`)));
assert.ok(linhasSeguidas.includes("**Classe:** Apelação Cível"));
assert.ok(linhasSeguidas.includes("**Data do julgamento:** 16/09/2026"));
assert.equal(prepararResposta(seguida), seguida);

const comPassos = prepararResposta(
  [
    `Processo: ${criminal}`,
    `Ementa: ${ementaCriminal}`,
    "Próximos passos",
    "1. Período",
    "2. Classe",
    "3. Comarca",
    "4. Expressão mais específica",
  ].join("\n"),
);
const linhasPassos = comPassos.split("\n");
const ementaUnica = linhasPassos.find((linha) => linha.startsWith("Ementa:")) ?? "";
assert.equal(ementaUnica, `Ementa: ${ementaCriminal}`);
assert.ok(!ementaUnica.includes("Próximos passos"));
assert.ok(!ementaUnica.includes("1. Período"));
const junto = prepararResposta(
  [`Processo: ${criminal}`, `Ementa: ${ementaCriminal}`, "**Link:**", link, "Classe: Apelação Criminal"].join("\n"),
);
assert.ok(junto.includes(`Link: ${link}`));
assert.ok(!junto.includes("**Link:**"));
assert.equal(junto.split("\n").filter((linha) => linha.startsWith("Link:")).length, 1);
assert.ok(junto.includes("Caso queira explorar mais julgados ou refinar a busca, dá para ajustar o recorte e manter o tema."));
assert.ok(junto.includes("- Período: datas de início e fim do julgamento."));
assert.ok(junto.includes("- Expressão mais específica: um termo mais estreito da ementa."));
assert.equal(junto.includes("- Comarca"), false);
assert.ok(junto.trim().endsWith("Se precisar de outro recorte, é só dizer."));
assert.equal(junto.split("\n").filter((linha) => linha === "Próximos passos").length, 1);
assert.equal(prepararResposta(junto), junto);

assert.deepEqual(linhasPassos.slice(-5), [
  "Próximos passos",
  "1. Período",
  "2. Classe",
  "3. Comarca",
  "4. Expressão mais específica",
]);

const comTitulo = prepararResposta(
  [
    `Processo: ${criminal}`,
    `Ementa: ${ementaCriminal}`,
    "---",
    "### Próximos passos",
    "",
    "Caso queira explorar mais julgados ou refinar a busca, dá para ajustar o recorte e manter o tema.",
    "",
    "- **Período:** o ano de 2026",
    "- **Classe:** Apelação Criminal",
  ].join("\n"),
);
const ementaDoTitulo = comTitulo.split("\n").find((linha) => linha.startsWith("Ementa:")) ?? "";
assert.equal(ementaDoTitulo.includes("Próximos passos"), false);
assert.ok(comTitulo.split("\n").some((linha) => linha.trim() === "### Próximos passos"));
assert.ok(comTitulo.includes("- **Período:** o ano de 2026"));

assert.equal(fraseDoPasso("Período: o ano de 2024."), "o ano de 2024");
assert.equal(fraseDoPasso("Classe: Apelação Criminal."), "Apelação Criminal");
assert.equal(fraseDoPasso('Expressão mais específica: "dano moral".'), "também dano moral");
assert.equal(fraseDoPasso("Período: datas de início e fim do julgamento."), null);

const amostra = [
  "A busca é ampla. Encontrei 80 julgados, então as 2 decisões abaixo são uma amostra.",
  "",
  "Consulta no TJSP: ementa \"roubo\", página 1.",
  "",
  `1. Processo: ${criminal}`,
  "Ementa: ROUBO.",
  "",
  `2. Processo: ${civel}`,
  "Ementa: ROUBO majorado.",
  "",
  "Próximos passos",
  "",
  "- Período: o ano de 2024.",
].join("\n");
const partes = partirResposta(amostra);
assert.match(partes.antes, /Consulta no TJSP/);
assert.equal(partes.decisoes.length, 2);
assert.match(partes.depois, /Próximos passos/);
assert.equal(podeVerMais(amostra), true);
assert.equal(podeVerMais(amostra.replace("página 1", "página 3")), false);

assert.deepEqual(
  termosDaConsulta('Consulta no TJSP: ementa "danos morais OU lucros", expressão "erro médico".'),
  ["danos", "morais", "lucros", "erro", "médico"],
);
const destaque = partirDestaque("ERRO MEDICO e medicos.", ["médico"]);
assert.deepEqual(destaque.filter((parte) => parte.destaque).map((parte) => parte.texto), ["MEDICO"]);
assert.deepEqual(acoesDaResposta("Pode pesquisar assim, ou ajustar o filtro."), [
  { rotulo: "Pesquisar assim", frase: "pesquisar", recorte: { confirmar: true } },
]);
assert.deepEqual(acoesDaResposta("A consulta não encontrou julgados com esses filtros."), [
  { rotulo: "Sem período", frase: "sem período", recorte: { sem_periodo: true } },
  { rotulo: "Qualquer classe", frase: "qualquer classe", recorte: { qualquer_classe: true } },
]);
assert.deepEqual(acoesDaResposta("Nas páginas lidas, as decisões eram dessa classe."), [
  { rotulo: "Qualquer classe", frase: "qualquer classe", recorte: { qualquer_classe: true } },
]);
assert.deepEqual(acoesDaResposta(`Processo: ${criminal}\nA consulta não encontrou julgados.`), []);

console.log("formatAnswer ok");
