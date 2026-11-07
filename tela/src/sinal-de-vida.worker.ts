/// <reference lib="webworker" />
// O sinal de vida sai de um Worker: o Chrome segura os temporizadores da página quando a janela fica
// minimizada (uma vez por minuto), mas não os de um Worker. Assim minimizar não desliga o painel.
let token = "";
let id: number | undefined;

async function enviar() {
  try {
    const r = await fetch("/api/sinal-de-vida", { method: "POST", headers: { "X-Tavares-Token": token } });
    self.postMessage(r.ok);
  } catch {
    self.postMessage(false);
  }
}

self.onmessage = (e: MessageEvent<{ token: string; intervaloMs: number }>) => {
  token = e.data.token;
  if (id !== undefined) clearInterval(id);
  enviar();
  id = self.setInterval(enviar, e.data.intervaloMs);
};
