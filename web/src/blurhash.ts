/** Decodifica um BlurHash numa imagem pequena, usada como fundo enquanto a imagem real chega. */

const CARACTERES = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz#$%*+,-.:;=?@[]^_{|}~";
const prontos = new Map<string, string>();

function base83(texto: string): number {
  let valor = 0;
  for (const caractere of texto) {
    valor = valor * 83 + CARACTERES.indexOf(caractere);
  }
  return valor;
}

function linear(valor: number): number {
  const v = valor / 255;
  return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
}

function srgb(valor: number): number {
  const v = Math.max(0, Math.min(1, valor));
  return Math.round(v <= 0.0031308 ? v * 12.92 * 255 : (1.055 * v ** (1 / 2.4) - 0.055) * 255);
}

function sinalPotencia(valor: number, expoente: number): number {
  return Math.sign(valor) * Math.abs(valor) ** expoente;
}

export function decodificar(hash: string, largura: number, altura: number): Uint8ClampedArray<ArrayBuffer> {
  const tamanho = base83(hash[0]);
  const linhas = Math.floor(tamanho / 9) + 1;
  const colunas = (tamanho % 9) + 1;
  const maximo = (base83(hash[1]) + 1) / 166;
  const cores: Array<[number, number, number]> = [];
  for (let indice = 0; indice < linhas * colunas; indice += 1) {
    if (indice === 0) {
      const valor = base83(hash.slice(2, 6));
      cores.push([linear(valor >> 16), linear((valor >> 8) & 255), linear(valor & 255)]);
      continue;
    }
    const valor = base83(hash.slice(4 + indice * 2, 6 + indice * 2));
    const quantizado = [Math.floor(valor / 361), Math.floor(valor / 19) % 19, valor % 19];
    cores.push(
      quantizado.map((q) => sinalPotencia((q - 9) / 9, 2) * maximo) as [number, number, number],
    );
  }
  const pixels = new Uint8ClampedArray(largura * altura * 4);
  for (let y = 0; y < altura; y += 1) {
    for (let x = 0; x < largura; x += 1) {
      let r = 0;
      let g = 0;
      let b = 0;
      for (let j = 0; j < linhas; j += 1) {
        for (let i = 0; i < colunas; i += 1) {
          const base = Math.cos((Math.PI * x * i) / largura) * Math.cos((Math.PI * y * j) / altura);
          const cor = cores[i + j * colunas];
          r += cor[0] * base;
          g += cor[1] * base;
          b += cor[2] * base;
        }
      }
      const posicao = 4 * (x + y * largura);
      pixels[posicao] = srgb(r);
      pixels[posicao + 1] = srgb(g);
      pixels[posicao + 2] = srgb(b);
      pixels[posicao + 3] = 255;
    }
  }
  return pixels;
}

/** O BlurHash como data URL. Decodifica uma vez por hash. */
export function fundoBorrado(hash: string, lado = 32): string {
  const pronto = prontos.get(hash);
  if (pronto !== undefined) {
    return pronto;
  }
  let url = "";
  try {
    const tela = document.createElement("canvas");
    tela.width = lado;
    tela.height = lado;
    const contexto = tela.getContext("2d");
    if (contexto) {
      contexto.putImageData(new ImageData(decodificar(hash, lado, lado), lado, lado), 0, 0);
      url = tela.toDataURL("image/png");
    }
  } catch {
    url = "";
  }
  prontos.set(hash, url);
  return url;
}
