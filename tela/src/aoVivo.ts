import { useEffect, useRef } from "react";
import { api, type Evento } from "./api/cliente";

/** Eventos ao vivo: a tela pergunta "o que aconteceu depois do evento N?" e a resposta espera até 25 s.
 *  Não depende de temporizador da página, então segue funcionando com a janela minimizada. */
type Ouvinte = (e: Evento) => void;
const ouvintes = new Set<Ouvinte>();
let ligado = false;

async function escutar() {
  let depois = -1;
  for (;;) {
    try {
      const espera = depois < 0 ? 0 : 25;
      const { data } = await api.GET("/api/eventos", { params: { query: { depois: Math.max(depois, 0), espera } } });
      if (data) {
        if (depois >= 0) data.eventos.forEach((e) => ouvintes.forEach((f) => f(e)));
        depois = data.ultimo;
      } else {
        await new Promise((ok) => setTimeout(ok, 2000));  // erro do servidor: espera antes de tentar de novo
      }
    } catch {
      await new Promise((ok) => setTimeout(ok, 2000));
    }
  }
}

/** Chama `recarregar` quando chegar evento de um dos tipos (ex.: "etapa", "fila"). */
export function useAoVivo(tipos: string[], recarregar: (e: Evento) => void) {
  const ref = useRef(recarregar);
  ref.current = recarregar;
  const chave = tipos.join(",");
  useEffect(() => {
    const aceitos = new Set(chave.split(","));
    const ouvinte: Ouvinte = (e) => { if (aceitos.has(e.tipo)) ref.current(e); };
    ouvintes.add(ouvinte);
    if (!ligado) { ligado = true; escutar(); }
    return () => { ouvintes.delete(ouvinte); };
  }, [chave]);
}
