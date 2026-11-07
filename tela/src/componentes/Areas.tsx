import { Film, FolderTree, ListChecks, Pause } from "lucide-react";
import type { Perfil } from "../api/cliente";

export function Estudio({ perfil }: { perfil: Perfil }) {
  return (
    <section className="estudio area" aria-label="Estúdio">
      <div className="area-topo"><span className="rotulo">Estúdio</span></div>
      <div className="area-corpo">
        <div className="vazio">
          <FolderTree size={32} />
          <strong>Nenhum nicho ainda</strong>
          <span className="dica" title={perfil.pasta_estudio}>Os nichos, canais e vídeos de {perfil.nome} vão aparecer aqui.</span>
        </div>
      </div>
    </section>
  );
}

export function Monitor() {
  return (
    <section className="monitor area" aria-label="Monitor">
      <div className="area-topo"><span className="rotulo">Monitor</span></div>
      <div className="vazio">
        <Film size={40} />
        <strong>Nada para mostrar</strong>
        <span>Escolha um vídeo no Estúdio para ver o que cada etapa produziu.</span>
      </div>
    </section>
  );
}

export function Inspetor({ semTopo = false }: { semTopo?: boolean }) {
  return (
    <section className={semTopo ? "area-corpo" : "inspetor area"} aria-label="Inspetor">
      {!semTopo && <div className="area-topo"><span className="rotulo">Inspetor</span></div>}
      <div className="vazio">
        <ListChecks size={32} />
        <span>As etapas, aprovações e perguntas do item escolhido aparecem aqui.</span>
      </div>
    </section>
  );
}

const MARCAS = ["0:00", "5:00", "10:00", "15:00", "20:00", "25:00", "30:00", "35:00"];

export function Fila({ semTopo = false }: { semTopo?: boolean }) {
  return (
    <section className={semTopo ? "" : "fila area"} aria-label="Fila">
      {!semTopo && (
        <div className="area-topo">
          <span className="rotulo">Fila</span>
          <div className="legenda-fila">
            <span><i style={{ background: "var(--fila-claude)" }} />Claude</span>
            <span><i style={{ background: "var(--fila-voz)" }} />Voz</span>
            <span><i style={{ background: "var(--fila-render)" }} />Montagem</span>
          </div>
          <button className="botao" disabled title="A fila chega com as etapas">
            <Pause size={14} /> Pausar
          </button>
        </div>
      )}
      <div>
        <div className="regua numeros" aria-hidden>{MARCAS.map((m) => <span key={m}>{m}</span>)}</div>
        <div className="vazio" style={{ height: 100 }}>
          <span>Nada na fila.</span>
        </div>
      </div>
    </section>
  );
}
