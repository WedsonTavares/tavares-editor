import { Check, ExternalLink, FileText, Film, FolderOpen, ListChecks, Pause, Play, Plus, RotateCcw, ScrollText, Trash2, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import {
  abrirPasta, api, doisDigitos, mensagemDeErro,
  type Canal, type Estilo, type Etapa, type ItemDaFila, type SituacaoDaFila, type Video,
} from "../api/cliente";
import { useAoVivo } from "../aoVivo";
import { Area, Janela, NOME_DO_FORMATO, SeloDeEstado } from "./Basicos";

/* ------------------------------------------------------------------ Monitor */

type PropsMonitor = { canal: Canal | null; video: Video | null; aoEscolherVideo: (v: Video | null) => void };

export function Monitor({ canal, video, aoEscolherVideo }: PropsMonitor) {
  return (
    <Area nome="Monitor" classe="monitor" extras={video && (
      <button className="botao" onClick={() => aoEscolherVideo(null)}>Voltar aos vídeos</button>
    )}>
      {video ? <Roteiro video={video} /> : canal ? <VideosDoCanal canal={canal} aoEscolher={aoEscolherVideo} /> : (
        <div className="vazio">
          <Film size={40} />
          <strong>Nada para mostrar</strong>
          <span>Escolha um canal no Estúdio.</span>
        </div>
      )}
    </Area>
  );
}

function VideosDoCanal({ canal, aoEscolher }: { canal: Canal; aoEscolher: (v: Video) => void }) {
  const [videos, setVideos] = useState<Video[] | null>(null);
  const [titulo, setTitulo] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);

  const carregar = useCallback(async () => {
    const { data } = await api.GET("/api/canais/{canal_id}/videos", { params: { path: { canal_id: canal.id } } });
    setVideos(data ?? []);
  }, [canal.id]);
  useEffect(() => { carregar(); }, [carregar]);

  const criar = async (e: React.FormEvent) => {
    e.preventDefault();
    setEnviando(true);
    const { data, error } = await api.POST("/api/canais/{canal_id}/videos", { params: { path: { canal_id: canal.id } }, body: { titulo } });
    setEnviando(false);
    if (error || !data) { setErro(mensagemDeErro(error)); return; }
    setTitulo("");
    aoEscolher(data);
  };

  return (
    <div className="area-corpo videos">
      <h3>{doisDigitos(canal.numero)} · {canal.nome}</h3>
      <form className="linha" onSubmit={criar}>
        <input className="entrada" value={titulo} onChange={(e) => setTitulo(e.target.value)} maxLength={120}
               placeholder="Título do vídeo novo (ex.: Como Roma acabou com os piratas?)" />
        <button className="botao principal" disabled={enviando || !titulo.trim()}><Plus size={14} /> Novo vídeo</button>
      </form>
      {erro && <p className="erro-texto">{erro}</p>}
      {videos?.length === 0 && <p className="dica">Nenhum vídeo ainda. O vídeo nasce de um título; a pauta automática chega com as etapas do canal.</p>}
      <div className="cartoes-video">
        {videos?.map((v) => (
          <button key={v.id} className="cartao-video" onClick={() => aoEscolher(v)}>
            <Film size={18} />
            <span className="numero numeros">{doisDigitos(v.numero)}</span>
            <span className="texto-cortado">{v.titulo}</span>
          </button>
        ))}
      </div>
    </div>
  );
}

function Roteiro({ video }: { video: Video }) {
  const [texto, setTexto] = useState<string | null>(null);
  const carregar = useCallback(async () => {
    const { data, response } = await api.GET("/api/videos/{video_id}/roteiro", { params: { path: { video_id: video.id } }, parseAs: "text" });
    setTexto(response.ok ? (data as unknown as string) : null);
  }, [video.id]);
  useEffect(() => { carregar(); }, [carregar]);
  useAoVivo(["etapa"], (e) => { if (e.dados.alvo_id === video.id) carregar(); });

  return texto ? (
    <div className="area-corpo documento"><pre>{texto}</pre></div>
  ) : (
    <div className="vazio">
      <ScrollText size={40} />
      <strong>{doisDigitos(video.numero)} · {video.titulo}</strong>
      <span>O roteiro aparece aqui quando a etapa Roteiro terminar. Rode a etapa no Inspetor.</span>
    </div>
  );
}

/* ------------------------------------------------------------------ Inspetor */

function link(modelo: string) {
  if (/^https?:\/\//.test(modelo)) return modelo;
  if (modelo.startsWith("@")) return `https://www.youtube.com/${modelo}`;
  return null;
}

type PropsInspetor = { canal: Canal | null; video: Video | null; estilos: Estilo[]; semTopo?: boolean };

export function Inspetor({ canal, video, estilos, semTopo = false }: PropsInspetor) {
  return (
    <Area nome="Inspetor" classe="inspetor" semTopo={semTopo}>
      {video ? <EtapasDoVideo video={video} /> : canal ? <DetalhesDoCanal canal={canal} estilos={estilos} /> : (
        <div className="vazio">
          <ListChecks size={32} />
          <span>As etapas, aprovações e perguntas do item escolhido aparecem aqui.</span>
        </div>
      )}
    </Area>
  );
}

function DetalhesDoCanal({ canal, estilos }: { canal: Canal; estilos: Estilo[] }) {
  const [erro, setErro] = useState("");
  const url = link(canal.canal_modelo);
  return (
    <div className="area-corpo detalhes">
      <h3>{doisDigitos(canal.numero)} · {canal.nome}</h3>
      <dl>
        <dt>Canal modelo</dt>
        <dd>{url ? <a href={url} target="_blank" rel="noreferrer">{canal.canal_modelo} <ExternalLink size={12} /></a> : canal.canal_modelo}</dd>
        <dt>Formato</dt><dd>{NOME_DO_FORMATO[canal.formato]}</dd>
        <dt>Estilo</dt><dd>{estilos.find((e) => e.id === canal.estilo)?.nome ?? canal.estilo}</dd>
        <dt>Voz</dt><dd>{canal.voz.nome}</dd>
        <dt>Pasta</dt><dd>{canal.pasta}</dd>
      </dl>
      <button className="botao" onClick={async () => setErro((await abrirPasta(canal.pasta)) ?? "")}><FolderOpen size={14} /> Abrir pasta</button>
      {erro && <p className="erro-texto">{erro}</p>}
    </div>
  );
}

function EtapasDoVideo({ video }: { video: Video }) {
  const [etapas, setEtapas] = useState<Etapa[]>([]);
  const [erro, setErro] = useState("");
  const [reprovando, setReprovando] = useState<Etapa | null>(null);

  const carregar = useCallback(async () => {
    const { data } = await api.GET("/api/videos/{video_id}/etapas", { params: { path: { video_id: video.id } } });
    setEtapas(data ?? []);
  }, [video.id]);
  useEffect(() => { carregar(); }, [carregar]);
  useAoVivo(["etapa"], (e) => { if (e.dados.alvo_tipo === "video" && e.dados.alvo_id === video.id) carregar(); });

  const acao = async (etapa: Etapa, qual: "rodar" | "aprovar" | "refazer") => {
    setErro("");
    const { error } = await api.POST(`/api/etapas/{etapa_id}/${qual}`, { params: { path: { etapa_id: etapa.id } } });
    if (error) setErro(mensagemDeErro(error));
    carregar();
  };

  return (
    <div className="area-corpo detalhes">
      <h3>{doisDigitos(video.numero)} · {video.titulo}</h3>
      <button className="botao" onClick={async () => setErro((await abrirPasta(video.pasta)) ?? "")}><FolderOpen size={14} /> Abrir pasta</button>
      {erro && <p className="erro-texto">{erro}</p>}
      <ol className="etapas">
        {etapas.map((e) => (
          <li key={e.id} className={`etapa trabalho-${e.trabalho}`}>
            <div className="etapa-topo">
              <span className="numero numeros">{e.numero}</span>
              <strong className="texto-cortado">{e.nome}</strong>
              <SeloDeEstado estado={e.estado} />
            </div>
            {e.mensagem && e.estado === "falhou" && <p className="erro-texto">{e.mensagem}</p>}
            {e.comentario && e.estado === "pronta" && <p className="dica">Para refazer: {e.comentario}</p>}
            {!e.disponivel ? (
              e.estado !== "bloqueada" && <p className="dica">Chega numa próxima versão do painel.</p>
            ) : (
              <div className="acoes-etapa">
                {["pronta", "falhou", "desatualizada"].includes(e.estado) && (
                  <button className="botao principal" onClick={() => acao(e, "rodar")}><Play size={14} /> Rodar</button>
                )}
                {e.estado === "esperando_aprovacao" && (
                  <>
                    <button className="botao principal" onClick={() => acao(e, "aprovar")}><Check size={14} /> Aprovar</button>
                    <button className="botao" onClick={() => setReprovando(e)}><X size={14} /> Reprovar</button>
                  </>
                )}
                {["concluida", "esperando_aprovacao"].includes(e.estado) && (
                  <button className="botao" onClick={() => acao(e, "refazer")} title="Guarda a versão atual em versoes/ e roda de novo">
                    <RotateCcw size={14} /> Refazer
                  </button>
                )}
              </div>
            )}
          </li>
        ))}
      </ol>
      {reprovando && <Reprovar etapa={reprovando} aoFechar={() => { setReprovando(null); carregar(); }} />}
    </div>
  );
}

function Reprovar({ etapa, aoFechar }: { etapa: Etapa; aoFechar: () => void }) {
  const [comentario, setComentario] = useState("");
  const [erro, setErro] = useState("");
  const enviar = async (e: React.FormEvent) => {
    e.preventDefault();
    const { error } = await api.POST("/api/etapas/{etapa_id}/reprovar", { params: { path: { etapa_id: etapa.id } }, body: { comentario } });
    if (error) setErro(mensagemDeErro(error));
    else aoFechar();
  };
  return (
    <Janela titulo={`Reprovar: ${etapa.nome}`} aoFechar={aoFechar}>
      <form className="formulario-janela" onSubmit={enviar}>
        <label className="campo">
          <span>O que mudar? O Claude refaz seguindo este comentário.</span>
          <textarea className="entrada area-texto" value={comentario} onChange={(e) => setComentario(e.target.value)} autoFocus rows={5} />
        </label>
        {erro && <p className="erro-texto">{erro}</p>}
        <div className="acoes">
          <button type="button" className="botao" onClick={aoFechar}>Cancelar</button>
          <button type="submit" className="botao principal" disabled={!comentario.trim()}>Reprovar</button>
        </div>
      </form>
    </Janela>
  );
}

/* ------------------------------------------------------------------ Fila */

export function useFila() {
  const [fila, setFila] = useState<SituacaoDaFila | null>(null);
  const carregar = useCallback(async () => {
    const { data } = await api.GET("/api/fila");
    if (data) setFila(data);
  }, []);
  useEffect(() => { carregar(); }, [carregar]);
  useAoVivo(["fila", "etapa"], () => { carregar(); });
  return fila;
}

export function Fila({ fila, semTopo = false }: { fila: SituacaoDaFila | null; semTopo?: boolean }) {
  const [log, setLog] = useState<ItemDaFila | null>(null);
  const alternar = () => api.POST(fila?.pausada ? "/api/fila/retomar" : "/api/fila/pausar");
  return (
    <Area nome="Fila" classe="fila" semTopo={semTopo} extras={
      <>
        <div className="legenda-fila">
          <span><i style={{ background: "var(--fila-claude)" }} />Claude</span>
          <span><i style={{ background: "var(--fila-voz)" }} />Voz</span>
          <span><i style={{ background: "var(--fila-render)" }} />Montagem</span>
        </div>
        <button className={fila?.pausada ? "botao principal" : "botao"} onClick={alternar} disabled={!fila}>
          {fila?.pausada ? <><Play size={14} /> Retomar</> : <><Pause size={14} /> Pausar</>}
        </button>
      </>
    }>
      <div className="trilha">
        {fila?.itens.length ? fila.itens.map((i) => (
          <div key={i.id} className={`bloco trabalho-${i.trabalho} item-${i.estado}`} title={`${i.perfil} · ${i.canal}`}>
            <strong className="texto-cortado">{i.etapa}</strong>
            <span className="texto-cortado">{i.video}</span>
            <span className="rodape-bloco">
              <SeloDeEstado estado={i.estado === "concluido" ? "concluida" : i.estado} />
              <span className="acoes-bloco">
                <button className="botao icone mini" title="Ver o log" onClick={() => setLog(i)}><FileText size={13} /></button>
                {i.estado === "na_fila" && (
                  <button className="botao icone mini" title="Tirar da fila" onClick={() => api.DELETE("/api/fila/{item_id}", { params: { path: { item_id: i.id } } })}>
                    <Trash2 size={13} />
                  </button>
                )}
              </span>
            </span>
          </div>
        )) : <div className="vazio"><span>Nada na fila. Cada etapa que rodar aparece aqui como um bloco, em ordem.</span></div>}
      </div>
      {fila?.pausada && fila.itens.some((i) => i.estado === "na_fila") && (
        <p className="aviso-fila">A fila está pausada. Clique em Retomar para começar.</p>
      )}
      {log && <LogDoItem item={log} aoFechar={() => setLog(null)} />}
    </Area>
  );
}

function LogDoItem({ item, aoFechar }: { item: ItemDaFila; aoFechar: () => void }) {
  const [texto, setTexto] = useState("");
  const carregar = useCallback(async () => {
    const { data } = await api.GET("/api/fila/{item_id}/log", { params: { path: { item_id: item.id } }, parseAs: "text" });
    setTexto((data as unknown as string) ?? "");
  }, [item.id]);
  useEffect(() => { carregar(); }, [carregar]);
  useAoVivo(["log"], (e) => { if (e.dados.item === item.id) carregar(); });
  return (
    <Janela titulo={`Log: ${item.etapa} de ${item.video}`} aoFechar={aoFechar} larga>
      <pre className="log">{texto || "Sem registro ainda."}</pre>
      <div className="acoes"><button className="botao" onClick={aoFechar}>Fechar</button></div>
    </Janela>
  );
}
