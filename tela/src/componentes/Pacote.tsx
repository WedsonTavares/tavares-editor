import { Check, ClipboardCopy, ExternalLink, Package } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api, type Video } from "../api/cliente";
import { useAoVivo } from "../aoVivo";

type Pacote = { titulo: string; descricao: string; tags: string[]; lembretes: string[]; enviar_em: string };

function Campo({ nome, valor, varias = false }: { nome: string; valor: string; varias?: boolean }) {
  const [copiado, setCopiado] = useState(false);
  const copiar = async () => {
    await navigator.clipboard.writeText(valor);
    setCopiado(true);
    window.setTimeout(() => setCopiado(false), 1500);
  };
  return (
    <div className="campo-pacote">
      <div className="campo-topo">
        <span className="rotulo">{nome}</span>
        <span className="dica numeros">{valor.length} caracteres</span>
        <button className="botao" onClick={copiar}>{copiado ? <><Check size={14} /> Copiado</> : <><ClipboardCopy size={14} /> Copiar</>}</button>
      </div>
      {varias ? <pre>{valor}</pre> : <p>{valor}</p>}
    </div>
  );
}

/** O pacote para você subir no YouTube Studio: o painel nunca envia nada sozinho (Q25). */
export function PacoteDePublicacao({ video }: { video: Video }) {
  const [pacote, setPacote] = useState<Pacote | null>(null);
  const carregar = useCallback(async () => {
    const { data } = await api.GET("/api/videos/{video_id}/pacote", { params: { path: { video_id: video.id } } });
    setPacote((data as Pacote | undefined) ?? null);
  }, [video.id]);
  useEffect(() => { carregar(); }, [carregar]);
  useAoVivo(["etapa"], (e) => { if (e.dados.alvo_tipo === "video" && e.dados.alvo_id === video.id) carregar(); });

  if (!pacote) return <div className="vazio"><Package size={40} /><span>O título, a descrição e as tags aparecem aqui depois da aprovação do vídeo final.</span></div>;
  return (
    <div className="area-corpo pacote">
      <Campo nome="Título" valor={pacote.titulo} />
      <Campo nome="Descrição" valor={pacote.descricao} varias />
      <Campo nome="Tags" valor={pacote.tags.join(", ")} />
      <ul className="lembretes">{pacote.lembretes.map((l) => <li key={l}>{l}</li>)}</ul>
      <a className="botao principal" href={pacote.enviar_em} target="_blank" rel="noreferrer">
        <ExternalLink size={14} /> Abrir a página de envio do YouTube
      </a>
      <p className="dica">O vídeo fica na pasta do vídeo (botão Abrir pasta no Inspetor). Você arrasta para o YouTube e cola os campos.</p>
    </div>
  );
}
