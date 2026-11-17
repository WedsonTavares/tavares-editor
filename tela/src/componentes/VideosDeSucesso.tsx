import { ArrowLeft, ExternalLink, Flame, LoaderCircle, Play, RefreshCw, Trophy, Video as IconeDeVideo } from "lucide-react";
import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { api, doisDigitos, formatarNumero as numero, mensagemDeErro, type Canal, type Video } from "../api/cliente";
import type { components } from "../api/schema";

type Coleta = components["schemas"]["VideosDoNicho"];
type VideoDoNicho = components["schemas"]["VideoDoNicho"];

const ha = (dias: number) => (dias < 1 ? "hoje" : `há ${Math.round(dias)} ${Math.round(dias) === 1 ? "dia" : "dias"}`);

/** Tarefa 120: os vídeos de sucesso de um nicho da pesquisa, em duas listas (os que mais deram certo e os quentes agora).
 *  "Fazer este vídeo" cria o vídeo no canal que você escolher, com o original anotado como modelo. */
export function VideosDeSucesso({ pesquisaId, indice, nome, canais, aoVoltar, aoCriado }: {
  pesquisaId: number; indice: number; nome: string; canais: Canal[]; aoVoltar: () => void; aoCriado: (canal: Canal, video: Video) => void;
}) {
  const [coleta, setColeta] = useState<Coleta | null>(null);
  const [buscando, setBuscando] = useState(false);
  const [erro, setErro] = useState("");
  const [fazendo, setFazendo] = useState<VideoDoNicho | null>(null);

  const buscar = useCallback(async () => {
    setBuscando(true); setErro("");
    const { data, error } = await api.POST("/api/pesquisas/{pesquisa_id}/nichos/{indice}/videos",
      { params: { path: { pesquisa_id: pesquisaId, indice } } });
    setBuscando(false);
    if (error || !data) setErro(mensagemDeErro(error)); else setColeta(data);
  }, [pesquisaId, indice]);
  const abriu = useRef("");  // uma busca só por abertura: a cota do YouTube não gasta em dobro
  useEffect(() => {
    const chave = `${pesquisaId}/${indice}`;
    if (abriu.current === chave) return;
    abriu.current = chave;
    (async () => {
      const { data } = await api.GET("/api/pesquisas/{pesquisa_id}/nichos/{indice}/videos",
        { params: { path: { pesquisa_id: pesquisaId, indice } } });
      if (data) setColeta(data); else buscar();  // a primeira vez busca no YouTube; depois abre o que ficou guardado
    })();
  }, [pesquisaId, indice, buscar]);

  const lista = (titulo: ReactNode, explicacao: string, videos: VideoDoNicho[]) => (
    <section aria-label={explicacao}>
      <h4>{titulo}</h4>
      <p className="dica">{explicacao}</p>
      {videos.length === 0 ? <p className="dica">Nenhum vídeo nesta lista.</p> : (
        <ol className="videos-de-sucesso">
          {videos.map((v) => (
            <li key={v.id}>
              <div className="candidato-topo">
                <a href={v.link} target="_blank" rel="noreferrer"><strong>{v.titulo}</strong> <ExternalLink size={12} /></a>
                <span className="selo-sucessos numeros">{numero(v.views)} views</span>
                <span className="dica numeros">{numero(v.views_por_dia)} por dia · {ha(v.dias)} · {v.canal}{v.do_nicho ? " (canal do nicho)" : ""}</span>
              </div>
              {fazendo?.id === v.id
                ? <FazerEsteVideo video={v} canais={canais} aoCancelar={() => setFazendo(null)} aoCriado={aoCriado} />
                : <div className="linha"><button className="botao" onClick={() => setFazendo(v)}><IconeDeVideo size={14} /> Fazer este vídeo</button></div>}
            </li>
          ))}
        </ol>
      )}
    </section>
  );

  return (
    <div className="videos-do-nicho">
      <div className="linha">
        <button className="botao" onClick={aoVoltar}><ArrowLeft size={14} /> Voltar aos nichos</button>
        <strong>Vídeos de sucesso: {nome}</strong>
      </div>
      {buscando && (
        <div className="vazio">
          <LoaderCircle size={24} className="girando" />
          <span>Buscando no YouTube os vídeos do nicho…</span>
        </div>
      )}
      {erro && <p className="erro-texto">{erro}</p>}
      {coleta && !buscando && (
        <>
          <p className="dica">
            Conferidos em {new Date(coleta.quando).toLocaleString("pt-BR")}, nos canais do nicho e na busca por
            {coleta.termos.length ? ` "${coleta.termos.join('", "')}"` : " eles"}{coleta.formato === "vertical" ? " (só Shorts)" : ""}.{" "}
            <button className="botao" onClick={buscar} title="Busca de novo no YouTube (gasta umas 600 unidades da cota grátis do dia)">
              <RefreshCw size={13} /> Buscar de novo</button>
          </p>
          {coleta.avisos.map((a) => <p key={a} className="aviso-linha">{a}</p>)}
          {lista(<><Trophy size={14} /> Os que mais deram certo</>, "Postados no último ano, dos mais vistos para os menos.", coleta.sucesso)}
          {lista(<><Flame size={14} /> Quentes agora</>, "Postados nos últimos 7 dias, dos que mais crescem por dia para os que menos.", coleta.quentes)}
        </>
      )}
    </div>
  );
}

/** O título do seu vídeo (começa pelo do original, para trocar) e o canal onde ele nasce. */
function FazerEsteVideo({ video, canais, aoCancelar, aoCriado }: {
  video: VideoDoNicho; canais: Canal[]; aoCancelar: () => void; aoCriado: (canal: Canal, video: Video) => void;
}) {
  const [titulo, setTitulo] = useState(video.sugestao);
  const [canalId, setCanalId] = useState<number | "">(canais.length === 1 ? canais[0].id : "");
  const [erro, setErro] = useState("");
  const [criando, setCriando] = useState(false);
  const criar = async () => {
    const canal = canais.find((c) => c.id === canalId);
    if (!canal) { setErro("Escolha o canal onde o vídeo nasce."); return; }
    setCriando(true); setErro("");
    // 17/11: só criar deixava o roteiro parado, e nada aparecia no Monitor; agora ele entra na fila, como no "Criar e começar"
    const { data, error } = await api.POST("/api/canais/{canal_id}/videos", { params: { path: { canal_id: canal.id } }, body: {
      titulo, comecar: true, modelo: { titulo: video.titulo, link: video.link, views: video.views, canal: video.canal } } });
    setCriando(false);
    if (error || !data) setErro(mensagemDeErro(error)); else aoCriado(canal, data);
  };
  if (canais.length === 0) return <p className="dica">Crie um canal primeiro: o vídeo nasce dentro de um canal seu.</p>;
  return (
    <div className="escolha">
      <label className="campo">
        <span>Título do seu vídeo (o roteiro conta o mesmo assunto do jeito do canal, sem copiar)</span>
        <input className="entrada" value={titulo} maxLength={120} onChange={(e) => setTitulo(e.target.value)} />
      </label>
      <label className="campo">
        <span>Em qual canal?</span>
        <select className="entrada" value={canalId} onChange={(e) => setCanalId(e.target.value ? Number(e.target.value) : "")}>
          <option value="">Escolha o canal</option>
          {canais.map((c) => <option key={c.id} value={c.id}>{doisDigitos(c.numero)} · {c.nome}</option>)}
        </select>
      </label>
      {erro && <p className="erro-texto">{erro}</p>}
      <div className="acoes">
        <button className="botao" onClick={aoCancelar}>Agora não</button>
        <button className="botao principal" disabled={criando || !titulo.trim() || canalId === ""} onClick={criar}>
          {criando ? <LoaderCircle size={14} className="girando" /> : <Play size={14} />} Criar e começar</button>
      </div>
    </div>
  );
}
