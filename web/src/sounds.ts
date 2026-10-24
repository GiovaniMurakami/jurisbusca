const CHAVE = "assessor-som";

let contexto: AudioContext | null = null;

export function somAtivo(): boolean {
  try {
    return localStorage.getItem(CHAVE) !== "0";
  } catch {
    return true;
  }
}

export function definirSom(ativo: boolean) {
  try {
    localStorage.setItem(CHAVE, ativo ? "1" : "0");
  } catch {
    // A preferência fica só nesta visita se o navegador recusar o armazenamento.
  }
}

export function tocar(tipo: "sai" | "chega") {
  if (!somAtivo()) {
    return;
  }
  const audio = audioContext();
  if (!audio) {
    return;
  }
  if (audio.state === "suspended") {
    void audio.resume();
  }
  if (tipo === "sai") {
    nota(audio, 620, 0, 0.09, 0.04);
    nota(audio, 880, 0.05, 0.1, 0.028);
    return;
  }
  nota(audio, 494, 0, 0.12, 0.035);
  nota(audio, 659, 0.08, 0.16, 0.03);
}

function audioContext(): AudioContext | null {
  const Ctx = window.AudioContext;
  if (!Ctx) {
    return null;
  }
  contexto ??= new Ctx();
  return contexto;
}

function nota(audio: AudioContext, frequencia: number, inicio: number, duracao: number, volume: number) {
  const osc = audio.createOscillator();
  const ganho = audio.createGain();
  const quando = audio.currentTime + inicio;
  osc.type = "sine";
  osc.frequency.setValueAtTime(frequencia, quando);
  ganho.gain.setValueAtTime(0.0001, quando);
  ganho.gain.exponentialRampToValueAtTime(volume, quando + 0.02);
  ganho.gain.exponentialRampToValueAtTime(0.0001, quando + duracao);
  osc.connect(ganho);
  ganho.connect(audio.destination);
  osc.start(quando);
  osc.stop(quando + duracao + 0.02);
}
