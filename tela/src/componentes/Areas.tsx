import { Check, CircleAlert, CircleCheck, ClipboardCopy, ExternalLink, FileText, Film, FolderOpen, ListChecks, MessageCircleQuestion, Pause, Play, Plus, RotateCcw, ScrollText, SquareTerminal, Trash2, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import {
  abrirPasta, api, doisDigitos, mensagemDeErro, urlDeMidia,
  type Canal, type Estilo, type Etapa, type ItemDaFila, type Pergunta, type SituacaoDaFila, type Video,
} from "../api/cliente";
import { useAoVivo } from "../aoVivo";
import { Area, Janela, NOME_DO_FORMATO, SeloDeEstado } from "./Basicos";
import { ConfirmarVoz, PartesDaNarracao } from "./Narracao";
import { MetricasDoVideoPublicado } from "./Metricas";
import { PacoteDePublicacao } from "./Pacote";
import { PlacarDoCanal } from "./Placar";
import { ApagarDoPainel } from "./Apagar";

/* ------------------------------------------------------------------ Monitor */

type PropsMonitor = { canal: Canal | null; video: Video | null; aoEscolherVideo: (v: Video | null) => void };

export function Monitor({ canal, video, aoEscolherVideo }: PropsMonitor) {
  return (
    <Area nome="Monitor" classe="monitor" extras={video && (
      <button className="botao" onClick={() => aoEscolherVideo(null)}>Voltar aos vídeos</button>
    )}>
      {video ? <VideoNoMonitor video={video} /> : canal ? <VideosDoCanal canal={canal} aoEscolher={aoEscolherVideo} /> : (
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
  const [apagando, setApagando] = useState<Video | null>(null);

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
          <div key={v.id} className="cartao-video-linha">
            <button className="cartao-video" onClick={() => aoEscolher(v)}>
              <Film size={18} />
              <span className="numero numeros">{doisDigitos(v.numero)}</span>
              <span className="texto-cortado">{v.titulo}</span>
            </button>
            <button className="botao icone mini" title="Apagar o vídeo" onClick={() => setApagando(v)}><Trash2 size={13} /></button>
          </div>
        ))}
      </div>
      {apagando && <ApagarDoPainel alvo={{ tipo: "video", id: apagando.id, nome: apagando.titulo }} aoFechar={() => setApagando(null)}
                                   aoApagado={() => { setApagando(null); carregar(); }} />}
      {!!videos?.length && <PlacarDoCanal canal={canal} />}
    </div>
  );
}

/** "quadro_01_003.0s.png" -> "3 s": o instante do vídeo que o quadro mostra. */
function segundosDoQuadro(nome: string) {
  const m = nome.match(/_(\d+(?:\.\d+)?)s\./);
  return m ? `${Number(m[1]).toLocaleString("pt-BR", { maximumFractionDigits: 1 })} s` : nome;
}

/** O que as etapas do vídeo produziram, em abas: o roteiro e o quadro-chave. */
function VideoNoMonitor({ video }: { video: Video }) {
  const [quadros, setQuadros] = useState<string[]>([]);
  const [aba, setAba] = useState<"roteiro" | "quadro-chave" | "narracao" | "video" | "pacote" | "metricas">("roteiro");
  const carregar = useCallback(async () => {
    const { data } = await api.GET("/api/videos/{video_id}/quadros", { params: { path: { video_id: video.id } } });
    const nomes = data?.quadros ?? [];
    setQuadros((antes) => {
      if (nomes.length && !antes.length) setAba("quadro-chave");  // quadro novo: mostra na hora
      return nomes;
    });
  }, [video.id]);
  useEffect(() => { setAba("roteiro"); carregar(); }, [carregar]);
  useAoVivo(["etapa"], (e) => { if (e.dados.alvo_tipo === "video" && e.dados.alvo_id === video.id) carregar(); });

  return (
    <div className="video-monitor">
      <nav className="abas-monitor" role="tablist">
        <button role="tab" aria-selected={aba === "roteiro"} onClick={() => setAba("roteiro")}>Roteiro</button>
        <button role="tab" aria-selected={aba === "quadro-chave"} onClick={() => setAba("quadro-chave")}>
          Quadro-chave{quadros.length ? ` (${quadros.length})` : ""}
        </button>
        <button role="tab" aria-selected={aba === "narracao"} onClick={() => setAba("narracao")}>Narração</button>
        <button role="tab" aria-selected={aba === "video"} onClick={() => setAba("video")}>Vídeo</button>
        <button role="tab" aria-selected={aba === "pacote"} onClick={() => setAba("pacote")}>Pacote</button>
        <button role="tab" aria-selected={aba === "metricas"} onClick={() => setAba("metricas")}>Métricas</button>
      </nav>
      {aba === "roteiro" ? <Roteiro video={video} /> : aba === "narracao" ? <PartesDaNarracao video={video} /> :
       aba === "video" ? <PlayerDoVideo video={video} /> : aba === "pacote" ? <PacoteDePublicacao video={video} /> :
       aba === "metricas" ? <MetricasDoVideoPublicado video={video} /> : quadros.length ? (
        <div className="area-corpo quadros">
          {quadros.map((q) => (
            <figure key={q}>
              <img src={urlDeMidia(`/api/videos/${video.id}/quadros/${encodeURIComponent(q)}`)} alt={`Quadro ${q}`} loading="lazy" />
              <figcaption>{segundosDoQuadro(q)}</figcaption>
            </figure>
          ))}
        </div>
      ) : (
        <div className="vazio">
          <Film size={40} />
          <span>Os quadros do começo, do meio e do fim aparecem aqui quando a etapa Quadro-chave terminar.</span>
        </div>
      )}
    </div>
  );
}

/** O vídeo montado: a prévia rápida (para o ritmo) e o final em 1080p. */
function PlayerDoVideo({ video }: { video: Video }) {
  const [qual, setQual] = useState<"final" | "previa" | null>(null);
  const [versao, setVersao] = useState(0);
  const conferir = useCallback(async () => {
    for (const previa of [false, true]) {
      const { response } = await api.GET("/api/videos/{video_id}/video", { params: { path: { video_id: video.id }, query: { previa } }, parseAs: "stream" });
      response.body?.cancel().catch(() => undefined);
      if (response.ok) { setQual(previa ? "previa" : "final"); setVersao((n) => n + 1); return; }
    }
    setQual(null);
  }, [video.id]);
  useEffect(() => { conferir(); }, [conferir]);
  useAoVivo(["etapa", "previa"], (e) => { if (e.dados.video_id === video.id || e.dados.alvo_id === video.id) conferir(); });

  if (!qual) return <div className="vazio"><Film size={40} /><span>A prévia aparece aqui durante a montagem, e o vídeo final quando ela terminar.</span></div>;
  return (
    <div className="area-corpo player">
      <p className="dica">{qual === "previa" ? "Prévia rápida (540x960) para conferir o ritmo. O final em 1080p ainda está montando." : "Vídeo final em 1080x1920."}</p>
      <div className="player-e-conferencia">
        <video key={`${qual}-${versao}`} controls preload="metadata"
               src={urlDeMidia(`/api/videos/${video.id}/video${qual === "previa" ? "?previa=true" : ""}`)} />
        {qual === "final" && <ConferenciaDoVideo video={video} versao={versao} />}
      </div>
    </div>
  );
}

/** O que a conferência mediu no vídeo final: volume, pico, quadros pretos, sincronia, resolução, codificação. */
function ConferenciaDoVideo({ video, versao }: { video: Video; versao: number }) {
  const [relatorio, setRelatorio] = useState<{ ok: boolean; itens: { nome: string; ok: boolean; detalhe: string }[] } | null>(null);
  useEffect(() => {
    api.GET("/api/videos/{video_id}/conferencia-video", { params: { path: { video_id: video.id } } })
      .then(({ data }) => setRelatorio(data ?? null));
  }, [video.id, versao]);
  if (!relatorio) return <p className="dica">A conferência do vídeo final roda logo depois da montagem.</p>;
  return (
    <div className="conferencia">
      <strong>{relatorio.ok ? "Conferência: tudo certo" : "Conferência: confira os pontos marcados"}</strong>
      <ul>
        {relatorio.itens.map((i) => (
          <li key={i.nome} className={i.ok ? "ok" : "atencao"}>
            {i.ok ? <CircleCheck size={14} /> : <CircleAlert size={14} />}
            <span><b>{i.nome}</b> · {i.detalhe}</span>
          </li>
        ))}
      </ul>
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

/** Na etapa 10, a parada para ouvir uma parte da narração vem antes do vídeo: aprovar ali é seguir para a montagem. */
function rotuloDeAprovar(e: Etapa): string {
  if (e.chave === "metricas") return "Aprovar a nova skill";
  if (e.chave !== "ajustes") return "Aprovar";
  return e.mensagem?.startsWith("Confira de ouvido") ? "Aprovar a narração e montar" : "Aprovar vídeo final";
}

export function Inspetor({ canal, video, estilos, semTopo = false }: PropsInspetor) {
  return (
    <Area nome="Inspetor" classe="inspetor" semTopo={semTopo}>
      {video ? <EtapasDoVideo video={video} canal={canal} /> : canal ? <DetalhesDoCanal canal={canal} estilos={estilos} /> : (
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
      <div className="acoes-etapa">
        <button className="botao" onClick={async () => setErro((await abrirPasta(canal.pasta)) ?? "")}><FolderOpen size={14} /> Abrir pasta</button>
        <button className="botao" title="Abre o Claude Code na pasta do canal, na conta livre da vez" onClick={async () => {
          const { error } = await api.POST("/api/canais/{canal_id}/terminal", { params: { path: { canal_id: canal.id } } });
          setErro(error ? mensagemDeErro(error) : "");
        }}><SquareTerminal size={14} /> Abrir no terminal</button>
      </div>
      {erro && <p className="erro-texto">{erro}</p>}
    </div>
  );
}

function EtapasDoVideo({ video, canal }: { video: Video; canal: Canal | null }) {
  const [etapas, setEtapas] = useState<Etapa[]>([]);
  const [erro, setErro] = useState("");
  const [reprovando, setReprovando] = useState<Etapa | null>(null);
  const [respondendo, setRespondendo] = useState<Etapa | null>(null);
  const [narrando, setNarrando] = useState<Etapa | null>(null);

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
      <div className="acoes-etapa">
        <button className="botao" onClick={async () => setErro((await abrirPasta(video.pasta)) ?? "")}><FolderOpen size={14} /> Abrir pasta</button>
        <button className="botao" title="Abre o Claude Code nesta pasta, na conta livre da vez" onClick={async () => {
          const { error } = await api.POST("/api/videos/{video_id}/terminal", { params: { path: { video_id: video.id } } });
          setErro(error ? mensagemDeErro(error) : "");
        }}><SquareTerminal size={14} /> Abrir no terminal</button>
      </div>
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
            {e.mensagem && ["esperando_conta", "esperando_aprovacao"].includes(e.estado) && <p className="dica">{e.mensagem}</p>}
            {e.comentario && e.estado === "pronta" && <p className="dica">Para refazer: {e.comentario}</p>}
            {!e.disponivel ? (
              e.estado !== "bloqueada" && <p className="dica">Chega numa próxima versão do painel.</p>
            ) : (
              <div className="acoes-etapa">
                {e.pela_aba && ["pronta", "falhou", "concluida"].includes(e.estado) && (
                  <p className="dica">Começa pela sua decisão, na aba {e.pela_aba} do vídeo.</p>
                )}
                {!e.pela_aba && ["pronta", "falhou", "desatualizada"].includes(e.estado) && (e.confirma_voz ? (
                  <button className="botao principal" onClick={() => setNarrando(e)}><Play size={14} /> Confirmar voz e narrar</button>
                ) : (
                  <button className="botao principal" onClick={() => acao(e, "rodar")}><Play size={14} /> Rodar</button>
                ))}
                {e.estado === "esperando_resposta" && (
                  <button className="botao principal" onClick={() => setRespondendo(e)}>
                    <MessageCircleQuestion size={14} /> Responder perguntas
                  </button>
                )}
                {e.estado === "esperando_aprovacao" && (
                  <>
                    <button className="botao principal" onClick={() => acao(e, "aprovar")}>
                      <Check size={14} /> {rotuloDeAprovar(e)}
                    </button>
                    <button className="botao" onClick={() => setReprovando(e)}>
                      <X size={14} /> {e.chave === "ajustes" ? "Pedir ajuste" : e.chave === "metricas" ? "Pedir outra proposta" : "Reprovar"}
                    </button>
                  </>
                )}
                {e.chave === "roteiro" && (
                  <button className="botao" title="Copia o pedido desta etapa para colar numa conversa com o Claude" onClick={async () => {
                    const { data } = await api.GET("/api/etapas/{etapa_id}/pedido", { params: { path: { etapa_id: e.id } }, parseAs: "text" });
                    if (data) await navigator.clipboard.writeText(data as unknown as string).catch(() => setErro("Não consegui copiar."));
                  }}><ClipboardCopy size={14} /> Copiar pedido</button>
                )}
                {!e.pela_aba && ["concluida", "esperando_aprovacao"].includes(e.estado) && (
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
      {narrando && <ConfirmarVoz etapa={narrando} canal={canal} aoFechar={() => { setNarrando(null); carregar(); }} />}
      {respondendo && <ResponderPerguntas etapa={respondendo} aoFechar={() => { setRespondendo(null); carregar(); }} />}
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
    <Janela titulo={etapa.chave === "ajustes" ? "Pedir ajuste no vídeo" : `Reprovar: ${etapa.nome}`} aoFechar={aoFechar}>
      <form className="formulario-janela" onSubmit={enviar}>
        <label className="campo">
          <span>{etapa.chave === "ajustes"
            ? "O que mudar? O Claude ajusta o projeto, o painel narra de novo só as cenas que mudaram de fala e remonta (a versão atual fica guardada)."
            : "O que mudar? O Claude refaz seguindo este comentário."}</span>
          <textarea className="entrada area-texto" value={comentario} onChange={(e) => setComentario(e.target.value)} autoFocus rows={5} />
        </label>
        {erro && <p className="erro-texto">{erro}</p>}
        <div className="acoes">
          <button type="button" className="botao" onClick={aoFechar}>Cancelar</button>
          <button type="submit" className="botao principal" disabled={!comentario.trim()}>{etapa.chave === "ajustes" ? "Pedir ajuste" : "Reprovar"}</button>
        </div>
      </form>
    </Janela>
  );
}

/** Com "varias", cada clique liga ou desliga a opção; a resposta vai como "A; B". */
function alternarOpcao(atual: string, opcao: string) {
  const escolhidas = atual ? atual.split("; ") : [];
  return (escolhidas.includes(opcao) ? escolhidas.filter((x) => x !== opcao) : [...escolhidas, opcao]).join("; ");
}

/** As perguntas do Claude no formato das rodadas: pergunta, opções e a recomendação já marcada. */
function ResponderPerguntas({ etapa, aoFechar }: { etapa: Etapa; aoFechar: () => void }) {
  const [perguntas, setPerguntas] = useState<Pergunta[]>([]);
  const [respostas, setRespostas] = useState<Record<string, string>>({});
  const [erro, setErro] = useState("");

  useEffect(() => {
    api.GET("/api/etapas/{etapa_id}/perguntas", { params: { path: { etapa_id: etapa.id } } }).then(({ data, error }) => {
      if (error || !data) { setErro(mensagemDeErro(error)); return; }
      setPerguntas(data.perguntas);
      setRespostas(Object.fromEntries(data.perguntas.map((p) => [p.id, p.recomendacao])));
    });
  }, [etapa.id]);

  const enviar = async (aceitarTodas: boolean) => {
    const { error } = await api.POST("/api/etapas/{etapa_id}/responder", {
      params: { path: { etapa_id: etapa.id } },
      body: aceitarTodas ? { aceitar_recomendacoes: true } : { respostas },
    });
    if (error) setErro(mensagemDeErro(error));
    else aoFechar();
  };
  const responder = (id: string, valor: string) => setRespostas((r) => ({ ...r, [id]: valor }));

  return (
    <Janela titulo={`O Claude perguntou: ${etapa.nome}`} aoFechar={aoFechar} larga>
      <div className="perguntas">
        {perguntas.map((p) => (
          <fieldset key={p.id} className="pergunta">
            <legend><span className="numero">{p.id}</span> {p.titulo}</legend>
            <p>{p.texto}</p>
            {p.opcoes?.length ? (
              <div className="opcoes" role="radiogroup">
                {p.opcoes.map((o) => (
                  <button key={o} type="button" role={p.varias ? "checkbox" : "radio"} className="voz"
                          aria-checked={p.varias ? (respostas[p.id] ?? "").split("; ").includes(o) : respostas[p.id] === o}
                          onClick={() => responder(p.id, p.varias ? alternarOpcao(respostas[p.id] ?? "", o) : o)}>
                    {o}{o === p.recomendacao && <small className="recomendado"> recomendado</small>}
                  </button>
                ))}
              </div>
            ) : (
              <textarea className="entrada area-texto" rows={3} value={respostas[p.id] ?? ""} onChange={(e) => responder(p.id, e.target.value)} />
            )}
            <p className="dica">➡️ Recomendação: {p.recomendacao}</p>
          </fieldset>
        ))}
      </div>
      {erro && <p className="erro-texto">{erro}</p>}
      <div className="acoes">
        <button className="botao" onClick={aoFechar}>Depois</button>
        <button className="botao" onClick={() => enviar(false)} disabled={!perguntas.length}>Enviar respostas</button>
        <button className="botao principal" onClick={() => enviar(true)} disabled={!perguntas.length}>
          <Check size={14} /> Sim, aceitar todas as recomendações
        </button>
      </div>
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
  const [andamento, setAndamento] = useState<Record<number, string>>({});
  const [progresso, setProgresso] = useState<Record<number, { feito: number; total: number; falta_s?: number }>>({});
  useAoVivo(["log"], (e) => setAndamento((a) => ({ ...a, [e.dados.item as number]: String(e.dados.texto) })));
  useAoVivo(["progresso"], (e) => setProgresso((p) => ({ ...p, [e.dados.item as number]: e.dados as { feito: number; total: number; falta_s?: number } })));
  const alternar = () => api.POST(fila?.pausada ? "/api/fila/retomar" : "/api/fila/pausar");
  const [erroDoBloco, setErroDoBloco] = useState<Record<number, string>>({});
  // só o bloco mais novo de cada etapa pode tentar de novo (os antigos ficam como histórico)
  const ultimoDaEtapa = new Map<number, number>();
  fila?.itens.forEach((i) => ultimoDaEtapa.set(i.etapa_id, Math.max(i.id, ultimoDaEtapa.get(i.etapa_id) ?? 0)));
  const tentarDeNovo = async (i: ItemDaFila) => {
    const { error } = await api.POST("/api/etapas/{etapa_id}/rodar", { params: { path: { etapa_id: i.etapa_id } } });
    setErroDoBloco((e) => ({ ...e, [i.id]: error ? mensagemDeErro(error) : "" }));
  };
  return (
    <Area nome="Fila" classe="fila" semTopo={semTopo} extras={
      <>
        <div className="legenda-fila">
          <span><i style={{ background: "var(--fila-claude)" }} />Claude</span>
          <span><i style={{ background: "var(--fila-voz)" }} />Voz</span>
          <span><i style={{ background: "var(--fila-render)" }} />Montagem</span>
        </div>
        <button className={fila?.pausada ? "botao principal" : "botao"} onClick={alternar} disabled={!fila}
                title={fila?.pausada ? "Retoma o que está na fila. Etapa que falhou volta pelo Tentar de novo, no bloco dela." : "Pausa depois do que está rodando"}>
          {fila?.pausada ? <><Play size={14} /> Retomar</> : <><Pause size={14} /> Pausar</>}
        </button>
      </>
    }>
      <div className="trilha">
        {fila?.itens.length ? fila.itens.map((i) => (
          <div key={i.id} className={`bloco trabalho-${i.trabalho} item-${i.estado}`} title={`${i.perfil} · ${i.canal}`}>
            <strong className="texto-cortado">{i.etapa}</strong>
            <span className="texto-cortado">{i.video}</span>
            <span className="texto-cortado perfil-bloco">{i.perfil} · {i.canal}</span>
            {i.estado === "rodando" && (
              <>
                {progresso[i.id]?.total ? (
                  <>
                    <span className="barra-andamento definida" role="progressbar" aria-valuenow={Math.round(100 * progresso[i.id].feito / progresso[i.id].total)}>
                      <i style={{ width: `${(100 * progresso[i.id].feito) / progresso[i.id].total}%` }} />
                    </span>
                    <span className="numeros ultima-linha">{Math.round((100 * progresso[i.id].feito) / progresso[i.id].total)}%
                      {progresso[i.id].falta_s ? ` · falta ~${Math.max(1, Math.round((progresso[i.id].falta_s ?? 0) / 60))} min` : ""}</span>
                  </>
                ) : <span className="barra-andamento" aria-label="Rodando"><i /></span>}
                {andamento[i.id] && <span className="texto-cortado ultima-linha" title={andamento[i.id]}>{andamento[i.id]}</span>}
              </>
            )}
            <span className="rodape-bloco">
              <SeloDeEstado estado={i.estado === "concluido" ? "concluida" : i.estado} />
              <span className="acoes-bloco">
                <button className="botao icone mini" title="Ver o log" onClick={() => setLog(i)}><FileText size={13} /></button>
                {i.estado === "na_fila" && (
                  <button className="botao icone mini" title="Tirar da fila" onClick={() => api.DELETE("/api/fila/{item_id}", { params: { path: { item_id: i.id } } })}>
                    <Trash2 size={13} />
                  </button>
                )}
                {i.estado === "falhou" && ultimoDaEtapa.get(i.etapa_id) === i.id && (
                  <button className="botao mini-texto" title="Põe a etapa na fila de novo" onClick={() => tentarDeNovo(i)}>
                    <RotateCcw size={12} /> Tentar de novo
                  </button>
                )}
              </span>
            </span>
            {erroDoBloco[i.id] && <span className="erro-texto texto-cortado" title={erroDoBloco[i.id]}>{erroDoBloco[i.id]}</span>}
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
