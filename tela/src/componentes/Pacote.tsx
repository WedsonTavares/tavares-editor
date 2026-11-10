import { Check, ClipboardCopy, ExternalLink, Package } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api, type PacoteDePublicacao as Pacote, type Video } from "../api/cliente";
import { useAoVivo } from "../aoVivo";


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
  const [versao, setVersao] = useState(0); // a capa refeita tem o mesmo nome: o número novo força a imagem nova
  const carregar = useCallback(async () => {
    const { data } = await api.GET("/api/videos/{video_id}/pacote", { params: { path: { video_id: video.id } } });
    setPacote(data ?? null);
    setVersao(Date.now());
  }, [video.id]);
  useEffect(() => { carregar(); }, [carregar]);
  useAoVivo(["etapa"], (e) => { if (e.dados.alvo_tipo === "video" && e.dados.alvo_id === video.id) carregar(); });

  if (!pacote) return <div className="vazio"><Package size={40} /><span>A capa, o título, a descrição e as tags aparecem aqui depois da aprovação do vídeo final.</span></div>;
  return (
    <div className="area-corpo pacote">
      {pacote.capa && (
        <div className="capa-pacote">
          <img src={`${pacote.capa}?v=${versao}`} alt="Capa do vídeo" />
          <div className="capa-lado">
            <span className="rotulo">Capa</span>
            <span className="dica">A capa.jpg está na pasta do vídeo. No YouTube Studio, suba ela como capa (miniatura).</span>
            <a className="botao" href={`${pacote.capa}?v=${versao}`} target="_blank" rel="noreferrer">
              <ExternalLink size={14} /> Ver em tamanho cheio
            </a>
          </div>
        </div>
      )}
      <Campo nome="Título" valor={pacote.titulo} />
      {(pacote.titulos_alternativos ?? []).map((t, i) => <Campo key={t} nome={`Título alternativo ${i + 1}`} valor={t} />)}
      <Campo nome="Descrição" valor={pacote.descricao} varias />
      <Campo nome="Tags" valor={pacote.tags.join(", ")} />
      {(pacote.palavras_chave ?? []).length > 0 && <Campo nome="Palavras-chave" valor={(pacote.palavras_chave ?? []).join(", ")} />}
      {pacote.comentario_fixado && <Campo nome="Comentário fixado" valor={pacote.comentario_fixado} />}
      <ul className="lembretes">{pacote.lembretes.map((l) => <li key={l}>{l}</li>)}</ul>
      <a className="botao principal" href={pacote.enviar_em} target="_blank" rel="noreferrer">
        <ExternalLink size={14} /> Abrir a página de envio do YouTube
      </a>
      <p className="dica">O vídeo fica na pasta do vídeo (botão Abrir pasta no Inspetor). Você arrasta para o YouTube e cola os campos.</p>
    </div>
  );
}
