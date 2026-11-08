import { useCallback, useEffect, useState } from "react";

/** As medidas dos painéis que você arrasta (como no Premiere) e o tamanho da tela. Ficam guardadas neste PC. */
export type Medidas = { estudio: number; inspetor: number; fila: number };
type Painel = keyof Medidas;

export const PADRAO: Medidas = { estudio: 288, inspetor: 360, fila: 220 };
const LIMITES: Record<Painel, [number, number]> = { estudio: [190, 560], inspetor: [260, 680], fila: [110, 640] };
const CHAVE_MEDIDAS = "tavares-layout";
const CHAVE_ESCALA = "tavares-escala";
export const ESCALAS = [0.9, 1, 1.1, 1.25, 1.4, 1.5];

function ler<T>(chave: string, padrao: T): T {
  try {
    const salvo = localStorage.getItem(chave);
    return salvo ? { ...padrao, ...JSON.parse(salvo) } : padrao;
  } catch {
    return padrao;
  }
}

function guardar(chave: string, valor: unknown) {
  try {
    localStorage.setItem(chave, JSON.stringify(valor));
  } catch {
    /* sem armazenamento (janela anônima): vale só até fechar */
  }
}

const limitar = (painel: Painel, v: number) => Math.round(Math.min(LIMITES[painel][1], Math.max(LIMITES[painel][0], v)));

/** Sem escolha guardada: 125% em telas largas (2K a 100% do Windows), 100% nas outras. */
const escalaInicial = () => (window.innerWidth >= 2300 ? 1.25 : 1);

/** O tamanho da tela (zoom da página inteira), para o painel ficar do jeito certo em monitores 2K e 4K. */
export function useEscala() {
  const [escala, setEscala] = useState<number>(() => ler(CHAVE_ESCALA, { valor: escalaInicial() }).valor);
  useEffect(() => {
    document.documentElement.style.setProperty("zoom", String(escala));
    guardar(CHAVE_ESCALA, { valor: escala });
  }, [escala]);
  return [escala, setEscala] as const;
}

export function useMedidas(escala: number) {
  const [medidas, setMedidas] = useState<Medidas>(() => ler(CHAVE_MEDIDAS, PADRAO));
  useEffect(() => { guardar(CHAVE_MEDIDAS, medidas); }, [medidas]);

  /** Começa a arrastar a divisória de um painel. O Estúdio cresce para a direita; o Inspetor e a Fila, para dentro. */
  const arrastar = useCallback((painel: Painel, e: React.PointerEvent<HTMLElement>) => {
    e.preventDefault();
    const alvo = e.currentTarget;
    alvo.setPointerCapture(e.pointerId);
    const inicio = { x: e.clientX, y: e.clientY, valor: medidas[painel] };
    document.body.classList.add(painel === "fila" ? "arrastando-linha" : "arrastando-coluna");
    const mover = (ev: PointerEvent) => {
      const dx = (ev.clientX - inicio.x) / escala;
      const dy = (ev.clientY - inicio.y) / escala;
      const valor = painel === "estudio" ? inicio.valor + dx : painel === "inspetor" ? inicio.valor - dx : inicio.valor - dy;
      setMedidas((m) => ({ ...m, [painel]: limitar(painel, valor) }));
    };
    const soltar = () => {
      alvo.removeEventListener("pointermove", mover);
      document.body.classList.remove("arrastando-linha", "arrastando-coluna");
    };
    alvo.addEventListener("pointermove", mover);
    alvo.addEventListener("pointerup", soltar, { once: true });
    alvo.addEventListener("pointercancel", soltar, { once: true });
  }, [medidas, escala]);

  /** Setas do teclado na divisória (acessibilidade): 16 px por toque. */
  const teclado = useCallback((painel: Painel, e: React.KeyboardEvent) => {
    const passo = { ArrowLeft: -16, ArrowRight: 16, ArrowUp: -16, ArrowDown: 16 }[e.key];
    if (passo === undefined) return;
    e.preventDefault();
    const sentido = painel === "estudio" ? 1 : -1;
    setMedidas((m) => ({ ...m, [painel]: limitar(painel, m[painel] + sentido * passo) }));
  }, []);

  const restaurar = useCallback((painel: Painel) => setMedidas((m) => ({ ...m, [painel]: PADRAO[painel] })), []);
  return { medidas, arrastar, teclado, restaurar };
}
