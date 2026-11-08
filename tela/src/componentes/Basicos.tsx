import { Clapperboard, MonitorPlay, RectangleVertical } from "lucide-react";
import { useEffect, type ReactNode } from "react";

/** O ícone da claquete e o nome: o do painel na escolha de perfil; depois, o de quem está usando (o do painel já
 *  aparece na aba da janela, pedido do Wedson em 08/11). */
export function Marca({ nome = "Tavares Editor", dica }: { nome?: string; dica?: string }) {
  return (
    <div className="marca" title={dica}>
      <span className="marca-icone" aria-hidden><Clapperboard size={14} strokeWidth={2.4} /></span>
      <span className="texto-cortado">{nome}</span>
    </div>
  );
}

export function Avatar({ nome, grande = false }: { nome: string; grande?: boolean }) {
  return <span className={grande ? "avatar grande" : "avatar"} aria-hidden>{nome.trim().charAt(0).toUpperCase() || "?"}</span>;
}

type PropsArea = { nome: string; classe?: string; semTopo?: boolean; extras?: ReactNode; children: ReactNode };

/** Uma área do editor (Estúdio, Monitor, Inspetor, Fila): rótulo no topo e o corpo embaixo. */
export function Area({ nome, classe = "", semTopo = false, extras, children }: PropsArea) {
  if (semTopo) return <section className="area-corpo" aria-label={nome}>{children}</section>;
  return (
    <section className={`area ${classe}`} aria-label={nome}>
      <div className="area-topo"><span className="rotulo">{nome}</span>{extras}</div>
      {children}
    </section>
  );
}

type PropsJanela = { titulo: string; aoFechar: () => void; children: ReactNode; larga?: boolean; papel?: "dialog" | "alertdialog" };

/** Janela por cima do editor (formulários e confirmações). Esc ou clique fora fecham. */
export function Janela({ titulo, aoFechar, children, larga = false, papel = "dialog" }: PropsJanela) {
  useEffect(() => {
    const aoTecla = (e: KeyboardEvent) => e.key === "Escape" && aoFechar();
    window.addEventListener("keydown", aoTecla);
    return () => window.removeEventListener("keydown", aoTecla);
  }, [aoFechar]);

  return (
    <div className="fundo-dialogo" onMouseDown={aoFechar}>
      <div className={larga ? "dialogo larga" : "dialogo"} role={papel} aria-modal aria-labelledby="janela-titulo"
           onMouseDown={(e) => e.stopPropagation()}>
        <h2 id="janela-titulo">{titulo}</h2>
        {children}
      </div>
    </div>
  );
}

type PropsDialogo = { titulo: string; texto: string; confirmar: string; aoConfirmar: () => void; aoCancelar: () => void };

export function Dialogo({ titulo, texto, confirmar, aoConfirmar, aoCancelar }: PropsDialogo) {
  return (
    <Janela titulo={titulo} aoFechar={aoCancelar} papel="alertdialog">
      <p>{texto}</p>
      <div className="acoes">
        <button className="botao" onClick={aoCancelar}>Cancelar</button>
        <button className="botao principal" onClick={aoConfirmar} autoFocus>{confirmar}</button>
      </div>
    </Janela>
  );
}

export type Formato = "vertical" | "longo";
export const NOME_DO_FORMATO: Record<Formato, string> = { vertical: "Vertical", longo: "Longo" };

/** "0:23.4": minuto, segundo e décimo, o bastante para pedir um ajuste no ponto certo (o player e a Decupagem usam). */
export function tempo(s: number) {
  const decimos = Math.floor(Math.max(0, s) * 10);
  return `${Math.floor(decimos / 600)}:${String(Math.floor(decimos / 10) % 60).padStart(2, "0")}.${decimos % 10}`;
}

export function IconeDoFormato({ formato, tamanho = 14 }: { formato: Formato; tamanho?: number }) {
  return formato === "vertical" ? <RectangleVertical size={tamanho} /> : <MonitorPlay size={tamanho} />;
}

const NOME_DO_ESTADO: Record<string, string> = {
  bloqueada: "Bloqueada", pronta: "Pronta", na_fila: "Na fila", rodando: "Rodando",
  esperando_resposta: "Esperando resposta", esperando_aprovacao: "Esperando aprovação",
  concluida: "Concluída", falhou: "Falhou", desatualizada: "Desatualizada", esperando_conta: "Esperando conta",
};

export function SeloDeEstado({ estado }: { estado: string }) {
  return <span className={`estado estado-${estado}`}>{NOME_DO_ESTADO[estado] ?? estado}</span>;
}
