import { ExternalLink, Film, FolderOpen, ListChecks, Pause } from "lucide-react";
import type { Canal, Estilo } from "../api/cliente";
import { Area } from "./Basicos";
import { abrirPasta, NOME_DO_FORMATO } from "./Estudio";

export function Monitor({ canal }: { canal: Canal | null }) {
  return (
    <Area nome="Monitor" classe="monitor">
      <div className="vazio">
        <Film size={40} />
        <strong>{canal ? canal.nome : "Nada para mostrar"}</strong>
        <span>{canal ? "Os vídeos deste canal vão aparecer aqui." : "Escolha um canal no Estúdio."}</span>
      </div>
    </Area>
  );
}

function link(modelo: string) {
  if (/^https?:\/\//.test(modelo)) return modelo;
  if (modelo.startsWith("@")) return `https://www.youtube.com/${modelo}`;
  return null;
}

export function Inspetor({ canal, estilos, semTopo = false }: { canal: Canal | null; estilos: Estilo[]; semTopo?: boolean }) {
  const estilo = estilos.find((e) => e.id === canal?.estilo);
  const url = canal ? link(canal.canal_modelo) : null;
  return (
    <Area nome="Inspetor" classe="inspetor" semTopo={semTopo}>
      {canal ? (
        <div className="area-corpo detalhes">
          <h3>{String(canal.numero).padStart(2, "0")} · {canal.nome}</h3>
          <dl>
            <dt>Canal modelo</dt>
            <dd>{url ? <a href={url} target="_blank" rel="noreferrer">{canal.canal_modelo} <ExternalLink size={12} /></a> : canal.canal_modelo}</dd>
            <dt>Formato</dt><dd>{NOME_DO_FORMATO[canal.formato]}</dd>
            <dt>Estilo</dt><dd>{estilo?.nome ?? canal.estilo}</dd>
            <dt>Voz</dt><dd>{canal.voz.nome}</dd>
            <dt>Pasta</dt><dd className="texto-quebrado">{canal.pasta}</dd>
          </dl>
          <button className="botao" onClick={() => abrirPasta(canal.pasta)}><FolderOpen size={14} /> Abrir pasta</button>
          <p className="dica">As etapas do canal (micropúblico, formato e pautas) chegam nas próximas versões.</p>
        </div>
      ) : (
        <div className="vazio">
          <ListChecks size={32} />
          <span>As etapas, aprovações e perguntas do item escolhido aparecem aqui.</span>
        </div>
      )}
    </Area>
  );
}

export function Fila({ semTopo = false }: { semTopo?: boolean }) {
  return (
    <Area nome="Fila" classe="fila" semTopo={semTopo} extras={
      <>
        <div className="legenda-fila">
          <span><i style={{ background: "var(--fila-claude)" }} />Claude</span>
          <span><i style={{ background: "var(--fila-voz)" }} />Voz</span>
          <span><i style={{ background: "var(--fila-render)" }} />Montagem</span>
        </div>
        <button className="botao" disabled title="A fila chega com as etapas"><Pause size={14} /> Pausar</button>
      </>
    }>
      <div className="trilha">
        <div className="vazio"><span>Nada na fila. Cada etapa que rodar aparece aqui como um bloco, em ordem.</span></div>
      </div>
    </Area>
  );
}
