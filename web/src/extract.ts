const MAX_CHARS = 12000;
const MAX_PAGES = 12;
const MAX_BYTES = 8 * 1024 * 1024;

export type Extracted = {
  text: string;
  clipped: boolean;
};

export async function extractFile(file: File): Promise<Extracted> {
  if (file.size > MAX_BYTES) {
    throw new Error("O arquivo passou de 8 MB.");
  }
  const name = file.name.toLowerCase();
  const raw = name.endsWith(".txt") || file.type.startsWith("text/")
    ? await file.text()
    : name.endsWith(".pdf") || file.type === "application/pdf"
      ? await extractPdf(file)
      : null;
  if (raw === null) {
    throw new Error("Envie um PDF com texto ou um arquivo .txt.");
  }
  const clean = raw.replace(/\s+/g, " ").trim();
  if (clean.length < 40) {
    throw new Error(
      "Não encontrei texto neste arquivo. Se o PDF for escaneado, cole o trecho na pergunta.",
    );
  }
  return {
    text: clean.slice(0, MAX_CHARS),
    clipped: clean.length > MAX_CHARS,
  };
}

async function extractPdf(file: File): Promise<string> {
  const [{ getDocument, GlobalWorkerOptions }, worker] = await Promise.all([
    import("pdfjs-dist"),
    import("pdfjs-dist/build/pdf.worker.min.mjs?url"),
  ]);
  GlobalWorkerOptions.workerSrc = worker.default;
  const data = new Uint8Array(await file.arrayBuffer());
  const pdf = await getDocument({ data }).promise;
  const parts: string[] = [];
  const pages = Math.min(pdf.numPages, MAX_PAGES);
  for (let number = 1; number <= pages; number += 1) {
    const page = await pdf.getPage(number);
    const content = await page.getTextContent();
    const line = content.items
      .map((item) => ("str" in item ? item.str : ""))
      .join(" ");
    parts.push(line);
    if (parts.join(" ").length >= MAX_CHARS) {
      break;
    }
  }
  return parts.join("\n");
}
