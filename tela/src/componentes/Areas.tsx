import { Bookmark, Check, ChevronLeft, ChevronRight, CircleAlert, CircleCheck, ClipboardCopy, ExternalLink, FileText, Film, FolderOpen, FolderUp, ListChecks, LoaderCircle, MessageCircle, MessageCircleQuestion, Pause, Play, Plus, RotateCcw, ScrollText, SquareTerminal, Trash2, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  abrirPasta, api, doisDigitos, mensagemDeErro, token, urlDeMidia,
  type Canal, type Estilo, type Etapa, type Ficha, type ItemDaFila, type ListaDaFicha, type Pauta, type SituacaoDaFila,
  type SkillPronta, type Video,
} from "../api/cliente";
import { useAoVivo } from "../aoVivo";
import { Area, Janela, NOME_DO_FORMATO, SeloDeEstado } from "./Basicos";
import { ConfirmarVoz, PartesDaNarracao } from "./Narracao";
import { MetricasDoVideoPublicado } from "./Metricas";
import { PacoteDePublicacao } from "./Pacote";
import { QuadrosDaRevisao } from "./QuadrosDaRevisao";
import { PlacarDoCanal } from "./Placar";
import { ApagarDoPainel } from "./Apagar";
import { BuscaDoDia, SeloDoDia } from "./BuscaDoDia";
import { ConversaDoItem } from "./Conversa";
import { DecupagemDoVideo } from "./Decupagem";
import { VersoesDeGancho } from "./Ganchos";
import { CanalEmIngles, VersaoEmIngles } from "./VersaoEmIngles";
import { tempo } from "./Basicos";
import { MaterialDoVideo } from "./Material";
import { estadoDoBloco, situacaoDaFila, situacaoDoBloco, ultimosDasEtapas } from "../situacaoDaFila";
import { doPerfilAberto, lerPerfilDaSessao } from "../perfil";

/** Tarefa 124: o Retomar de um vídeo (roda só ele) ou de todos, com o perfil aberto. */
function retomarFila(videoId?: number) {
  const perfil = lerPerfilDaSessao();
  return api.POST("/api/fila/retomar", { params: { query: {
    ...(perfil ? { perfil_id: perfil.id } : {}), ...(videoId != null ? { video_id: videoId } : {}) } } });
}

/* ------------------------------------------------------------------ Monitor */

type PropsMonitor = { canal: Canal | null; video: Video | null; aoEscolherVideo: (v: Video | null) => void };

export function Monitor({ canal, video, aoEscolherVideo }: PropsMonitor) {
  return (
    <Area nome="Monitor" classe="monitor" extras={canal && (
      <span className="topo-monitor">
        {/* onde você está: o canal e, com um vídeo aberto, o vídeo */}
        <span className="trilha" title={video ? `${canal.nome} › ${video.titulo}` : canal.nome}>
          <span className="texto-cortado">{doisDigitos(canal.numero)} {video ? canal.nome : <strong>{canal.nome}</strong>}</span>
          {video && <>
            <span aria-hidden="true">›</span>
            <strong className="texto-cortado">{doisDigitos(video.numero)} · {video.titulo}</strong>
          </>}
        </span>
        {video && <button className="botao" onClick={() => aoEscolherVideo(null)}>Voltar aos vídeos</button>}
      </span>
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

/** A skill do canal (Q36): as regras que todo vídeo segue, com a versão, e o aviso dos 30 dias sem vídeo validado. */
function SkillDoCanal({ canal }: { canal: Canal }) {
  const [skill, setSkill] = useState<{ versao: number; texto: string; data?: string | null; revisar: boolean; dias: number } | null | undefined>(undefined);
  const carregar = useCallback(async () => {
    const { data, response } = await api.GET("/api/canais/{canal_id}/skill", { params: { path: { canal_id: canal.id } } });
    setSkill(response.ok && data ? data : null);
  }, [canal.id]);
  useEffect(() => { setSkill(undefined); carregar(); }, [carregar]);
  useAoVivo(["etapa"], (e) => { if (e.dados.alvo_tipo === "canal" && e.dados.alvo_id === canal.id) carregar(); });
  if (skill === undefined) return null;
  if (skill === null) return <SemSkill canal={canal} aoUsar={carregar} />;
  return (
    <section className="secao-canal">
      <details>
        <summary>Skill do canal · versão {skill.versao}{skill.data ? `, de ${new Date(skill.data).toLocaleDateString("pt-BR")}` : ""}</summary>
        <div className="documento"><pre>{skill.texto}</pre></div>
      </details>
      {skill.revisar && <p className="dica aviso-texto">Há {skill.dias} dias sem vídeo validado desde esta versão: revise a skill antes do próximo lote.</p>}
    </section>
  );
}

/** Canal sem skill (tarefa 40): se a pasta do nicho tem uma skill pronta (a que o Claude do Cowork deixou, por
 *  exemplo), o painel oferece usar essa, sem copiar pasta à mão. Sem nenhuma, o aviso de sempre. */
function SemSkill({ canal, aoUsar }: { canal: Canal; aoUsar: () => void }) {
  const [prontas, setProntas] = useState<SkillPronta[]>([]);
  const [erro, setErro] = useState("");
  useEffect(() => {
    let vale = true;
    api.GET("/api/canais/{canal_id}/skills-prontas", { params: { path: { canal_id: canal.id } } })
      .then(({ data }) => { if (vale) setProntas(data ?? []); });
    return () => { vale = false; };
  }, [canal.id]);
  const usar = async (s: SkillPronta) => {
    setErro("");
    const { error } = await api.POST("/api/canais/{canal_id}/skill/usar", { params: { path: { canal_id: canal.id } }, body: { caminho: s.caminho } });
    if (error) setErro(mensagemDeErro(error)); else aoUsar();
  };
  if (!prontas.length) return <p className="dica">O canal ainda não tem skill: ela nasce na etapa 4 (Dissecar formato), na aba Etapas do Inspetor.</p>;
  return (
    <section className="secao-canal">
      <h4>Skill do canal</h4>
      <p className="dica">O canal ainda não tem skill, mas achei uma pronta na pasta do nicho. A skill são as regras que todo vídeo do
        canal segue. Usando esta, não precisa rodar o estudo do canal (etapas 3 e 4).</p>
      {prontas.map((s) => (
        <div key={s.caminho} className="linha">
          <span className="texto-cortado" title={s.caminho}><strong>{s.titulo}</strong> <span className="dica">em {s.caminho}</span></span>
          <button className="botao principal" onClick={() => usar(s)}><Check size={14} /> Usar esta skill</button>
        </div>
      ))}
      {erro && <p className="erro-texto">{erro}</p>}
    </section>
  );
}

/** Com etapa esperando na fila pausada (ela sempre abre pausada), o aviso e o Retomar ali mesmo. Tarefa 124: dentro de um
 *  vídeo, o aviso é das etapas dele, e o Retomar roda só ele. */
function AvisoDeFilaPausada({ videoId }: { videoId?: number }) {
  const fila = useFila();
  if (!fila) return null;
  if (videoId == null) {
    if (!fila.pausada || !fila.itens.some((i) => i.estado === "na_fila")) return null;
    return (
      <div className="aviso-caixa">
        <span>Tem etapa na fila, mas a fila está pausada (ela sempre abre assim, para nada rodar sem você).</span>
        <button className="botao principal" onClick={() => retomarFila()}><Play size={14} /> Retomar a fila</button>
      </div>
    );
  }
  const soOutro = fila.so_video != null && fila.so_video !== videoId;
  if (!(fila.pausada || soOutro) || !fila.itens.some((i) => i.estado === "na_fila" && i.video_id === videoId)) return null;
  return (
    <div className="aviso-caixa">
      <span>{fila.pausada ? "Este vídeo tem etapa na fila, mas a fila está pausada (ela sempre abre assim, para nada rodar sem você)."
        : "Este vídeo tem etapa na fila, mas a fila está rodando só outro vídeo."}</span>
      <button className="botao principal" title="Roda só este vídeo, e as próximas etapas dele. Os outros vídeos esperam até você retomar cada um."
              onClick={() => retomarFila(videoId)}><Play size={14} /> Retomar este vídeo</button>
    </div>
  );
}

/** O próximo passo do vídeo, pela etapa em que ele parou. */
function proximoPasso(v: Video): string {
  const etapa = v.etapa_atual ?? "";
  switch (v.estado_atual) {
    case "pronta": return etapa === "Métricas e decisão" ? "Próximo: a decisão, na aba Métricas" : `Próximo: rodar ${etapa}`;
    case "na_fila": return `${etapa} na fila`;
    case "rodando": return `Rodando ${etapa}`;
    case "esperando_aprovacao": return `Conferir e aprovar ${etapa}`;
    case "esperando_resposta": return `Responder as perguntas de ${etapa}`;
    case "esperando_conta": return `${etapa} esperando conta do Claude`;
    case "falhou": return `${etapa} falhou: tentar de novo`;
    case "desatualizada": return `Rodar ${etapa} de novo`;
    default: return etapa;
  }
}

/** A situação do vídeo no cartão: publicado, pronto ou o próximo passo. */
function SituacaoDoVideo({ v }: { v: Video }) {
  if (v.publicado) return <span className="estado estado-concluida">Publicado{v.etapa_atual ? ` · falta ${v.etapa_atual}` : ""}</span>;
  if (!v.etapa_atual || !v.estado_atual) return <span className="estado estado-concluida">Pronto</span>;
  return <span className="situacao-video"><span className="texto-cortado">{proximoPasso(v)}</span> <SeloDeEstado estado={v.estado_atual} /></span>;
}

/** O canal no Monitor (tarefa 27): os vídeos com a etapa em que estão, as pautas para fazer e, por último, um título livre. */
function VideosDoCanal({ canal, aoEscolher }: { canal: Canal; aoEscolher: (v: Video) => void }) {
  const [videos, setVideos] = useState<Video[] | null>(null);
  const [lista, setLista] = useState<Pauta[]>([]);
  const [fichas, setFichas] = useState<Ficha[]>([]);  // tarefa 40: as fichas prontas na pasta do nicho
  const [titulo, setTitulo] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState<number | string | null>(null);
  const [jeito, setJeito] = useState<"pauta" | "material">("pauta");  // decisão Q37: o vídeo novo pergunta o jeito
  const dinamico = canal.estilo === "dinamico";  // tarefa 102: o Material dinâmico é feito só com o material
  const [formatoDinamico, setFormatoDinamico] = useState<"vertical" | "longo">("vertical");
  const [escolha, setEscolha] = useState<Escolha>(ESCOLHA_DO_CANAL);  // 12/11: o visual e a duração só do próximo vídeo
  useEffect(() => { setEscolha(ESCOLHA_DO_CANAL); }, [canal.id]);
  const [apagando, setApagando] = useState<Video | null>(null);
  const [aviso, setAviso] = useState("");

  const atual = useRef(canal.id);
  atual.current = canal.id;
  const carregar = useCallback(async () => {
    const [{ data: v }, { data: p }, { data: f }] = await Promise.all([
      api.GET("/api/canais/{canal_id}/videos", { params: { path: { canal_id: canal.id } } }),
      api.GET("/api/canais/{canal_id}/pautas", { params: { path: { canal_id: canal.id } } }),
      api.GET("/api/canais/{canal_id}/fichas", { params: { path: { canal_id: canal.id } } }),
    ]);
    if (atual.current !== canal.id) return;  // resposta atrasada de outro canal não entra
    setVideos(v ?? []);
    setLista(p ?? []);
    setFichas(f ?? []);
  }, [canal.id]);
  useEffect(() => { setErro(""); setVideos(null); setLista([]); setFichas([]); carregar(); }, [carregar]);
  // só as etapas dos vídeos deste canal mudam o que aparece aqui
  useAoVivo(["etapa"], (e) => {  // as etapas dos vídeos deste canal e as do próprio canal (o lote de pautas)
    if ((e.dados.alvo_tipo === "video" && videos?.some((v) => v.id === e.dados.alvo_id))
        || (e.dados.alvo_tipo === "canal" && e.dados.alvo_id === canal.id)) carregar();
  });

  const criar = async (body: { titulo?: string; pauta?: number; comecar?: boolean; jeito?: "pauta" | "material"; ficha?: string;
                               visual?: Visual | null; duracao?: 60 | 90 | 100 | null; formato?: "longo" },
                       qual: number | string) => {
    setEnviando(qual); setErro("");
    if (!body.ficha && body.jeito !== "material") {
      body = { ...body, ...(escolha.formato === "longo" ? { formato: "longo" as const } : corpoDaEscolha(escolha)) };  // tarefa 100
    }
    const { data, error } = await api.POST("/api/canais/{canal_id}/videos", { params: { path: { canal_id: canal.id } }, body });
    setEnviando(null);
    if (error || !data) { setErro(mensagemDeErro(error)); carregar(); return; }
    setTitulo("");
    aoEscolher(data);
  };

  const paraFazer = lista.filter((p) => !p.video_id && p.aprovada === true);
  const fichasLivres = fichas.filter((f) => !f.video_id);
  const fichasFeitas = fichas.length - fichasLivres.length;
  const paraAprovar = lista.filter((p) => !p.video_id && p.aprovada == null);
  const decidir = async (p: Pauta, aprovada: boolean) => {
    const { error } = await api.PUT("/api/canais/{canal_id}/pautas/{numero}", { params: { path: { canal_id: canal.id, numero: p.numero } }, body: { aprovada } });
    if (error) setErro(mensagemDeErro(error));
    carregar();
  };
  const gerarPautas = async () => {  // a etapa 5, antes de cada lote: confere o canal modelo e propõe 15 pautas
    setErro(""); setAviso("");
    const cinco = (await lerEtapas({ tipo: "canal", id: canal.id })).data?.find((e) => e.numero === 5);
    if (!cinco || cinco.estado === "bloqueada") { setErro("Rode antes o estudo do canal (etapas 3 e 4), na aba Etapas do Inspetor."); return; }
    if (["na_fila", "rodando", "esperando_conta"].includes(cinco.estado)) { setAviso("O lote de pautas já está na fila."); return; }
    // o primeiro lote roda; os seguintes refazem a etapa (o lote novo substitui as pautas ainda não revisadas)
    const qual = ["pronta", "falhou", "desatualizada"].includes(cinco.estado) ? "rodar" : "refazer";
    const { error } = await api.POST(`/api/etapas/{etapa_id}/${qual}`, { params: { path: { etapa_id: cinco.id } } });
    if (error) setErro(mensagemDeErro(error));
    else setAviso("O lote de pautas entrou na fila. Quando terminar, as pautas aparecem aqui para você aprovar.");
  };
  return (
    <div className="area-corpo videos">
      <div className="titulo-do-canal">  {/* tarefa 84: a busca do dia, ao lado do nome do canal */}
        <h3>{doisDigitos(canal.numero)} · {canal.nome}</h3>
        <BuscaDoDia canal={canal} aoTerminar={carregar} />
      </div>
      <AvisoDeFilaPausada />
      {erro && <p className="erro-texto">{erro}</p>}

      <section className="secao-canal">
        <h4>Vídeos do canal</h4>
        {videos?.length === 0 && <p className="dica">Nenhum vídeo ainda. Comece por uma pauta, logo abaixo, ou por um título seu.</p>}
        <div className="cartoes-video">
          {videos?.map((v) => (
            <div key={v.id} className="cartao-video-linha">
              <button className="cartao-video" onClick={() => aoEscolher(v)} title="Abrir o vídeo: as etapas ficam no Inspetor, à direita">
                <Film size={18} />
                <span className="numero numeros">{doisDigitos(v.numero)}</span>
                <span className="texto-cortado">{v.titulo}</span>
                {v.relacao && v.pai_numero != null && (  /* tarefa 24: o corte vertical filho e a versão de gancho */
                  <span className="dica" title={v.relacao === "vertical" ? "Corte vertical: usa o material do vídeo de origem" : "Versão de gancho"}>
                    {v.relacao === "vertical" ? "vertical" : v.relacao === "take" ? `take ${v.variante ?? ""}` : `gancho ${v.variante ?? ""}`} de {doisDigitos(v.pai_numero)}
                  </span>
                )}
                <SituacaoDoVideo v={v} />
              </button>
              {!v.publicado && v.etapa_atual && (
                <button className="botao" onClick={() => aoEscolher(v)} title="Abre o vídeo no ponto em que parou"><Play size={14} /> Continuar</button>
              )}
              <button className="botao icone mini apagar-video" title="Apagar o vídeo" onClick={() => setApagando(v)}><Trash2 size={13} /></button>
            </div>
          ))}
        </div>
      </section>

      {paraAprovar.length > 0 && (
        <section className="secao-canal">
          <h4>Pautas para aprovar ({paraAprovar.length})</h4>
          <p className="dica">O lote que o Claude propôs. Aprovada vai para "Pautas para fazer"; descartada sai da lista.</p>
          <ul className="pautas">
            {paraAprovar.map((p) => (
              <li key={p.numero} className="pauta">
                <div className="pauta-topo">
                  <span className="numero numeros">{doisDigitos(p.numero)}</span>
                  <strong>{p.titulo}</strong>
                </div>
                <SeloDoDia p={p} />
                {p.tema && <span className="dica">{p.tema}</span>}
                {p.original && <span className="dica">Modela: {p.original}{p.views_do_original ? ` · ${p.views_do_original} views` : ""}</span>}
                {p.a_conferir.map((c) => <span key={c} className="dica aviso-texto">A conferir: {c}</span>)}
                <div className="linha">
                  <button className="botao principal" onClick={() => decidir(p, true)}><Check size={14} /> Aprovar</button>
                  <button className="botao" onClick={() => decidir(p, false)}><X size={14} /> Descartar</button>
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}

      {paraFazer.length > 0 && (
        <section className="secao-canal">
          <h4>Pautas para fazer</h4>
          <p className="dica">{dinamico  /* 14/11: no Material dinâmico, a pauta vira vídeo pelo material */
            ? "Aprovadas para o canal. \"Criar\" faz o vídeo com os fatos da pauta (no pauta.md da pasta dele); depois você manda a gameplay, a voz e o resto na aba Material."
            : "Aprovadas para o canal. \"Criar e começar\" cria o vídeo com os fatos da pauta e já põe o roteiro na fila."}</p>
          <ul className="pautas">
            {paraFazer.map((p) => (
              <li key={p.numero} className="pauta">
                <div className="pauta-topo">
                  <span className="numero numeros">{doisDigitos(p.numero)}</span>
                  <strong>{p.titulo}</strong>
                </div>
                <SeloDoDia p={p} />
                {p.original && <span className="dica">Original: {p.original}{p.views_do_original ? ` · ${p.views_do_original} views` : ""}</span>}
                {p.a_conferir.map((c) => <span key={c} className="dica aviso-texto">A conferir: {c}</span>)}
                {p.numero_ocupado_por && (
                  <span className="dica">O número {doisDigitos(p.numero)} já é do vídeo "{p.numero_ocupado_por}": este sai com o próximo número.
                    Se aquele foi criado por engano, apague-o antes (lixeira no cartão dele).</span>
                )}
                <div className="linha">
                  {dinamico ? (
                    <button className="botao principal" disabled={enviando !== null}
                            onClick={() => criar({ pauta: p.numero, jeito: "material", ...(formatoDinamico === "longo" ? { formato: "longo" as const } : {}) }, p.numero)}>
                      {enviando === p.numero ? <LoaderCircle size={14} className="girando" /> : <FolderUp size={14} />}
                      {formatoDinamico === "longo" ? " Criar vídeo longo" : " Criar Short"}
                    </button>
                  ) : (
                    <button className="botao principal" disabled={enviando !== null} onClick={() => criar({ pauta: p.numero, comecar: true }, p.numero)}>
                      {enviando === p.numero ? <LoaderCircle size={14} className="girando" /> : <Play size={14} />} Criar e começar
                    </button>
                  )}
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="secao-canal">
        <div className="linha">
          <button className="botao" onClick={gerarPautas} title="Etapa 5: confere o que o canal modelo postou por último e propõe 15 pautas para você aprovar">
            <ListChecks size={14} /> Gerar 15 pautas novas
          </button>
        </div>
        {aviso && <p className="dica">{aviso}</p>}
      </section>
      <SkillDoCanal canal={canal} />

      {fichasLivres.length > 0 && (
        <section className="secao-canal">
          <h4>Fichas para fazer ({fichasLivres.length})</h4>
          <p className="dica">Fichas prontas na pasta do nicho. "Criar" faz o vídeo, traz a ficha com o que ela já tem e abre a aba
            Material, que mostra o que falta, onde pegar e o que fazer.{fichasFeitas ? ` ${fichasFeitas} já ${fichasFeitas === 1 ? "virou" : "viraram"} vídeo.` : ""}</p>
          <ul className="pautas">
            {fichasLivres.map((f) => (
              <li key={f.id} className="pauta">
                <div className="pauta-topo">
                  {f.numero != null && <span className="numero numeros">{doisDigitos(f.numero)}</span>}
                  <strong>{f.titulo}</strong>
                </div>
                <span className="dica">{[f.formato, f.pede ? `${f.tem} de ${f.pede} arquivos prontos` : ""].filter(Boolean).join(" · ")}</span>
                {f.quando && <span className="dica">Quando dá para fazer: {f.quando}</span>}
                <div className="linha">
                  <button className="botao principal" disabled={enviando !== null} onClick={() => criar({ ficha: f.id }, `ficha:${f.id}`)}>
                    {enviando === `ficha:${f.id}` ? <LoaderCircle size={14} className="girando" /> : <Play size={14} />} Criar
                  </button>
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}

      {dinamico && (  /* tarefa 102: o Material dinâmico, o Short ou o vídeo longo, sempre com o seu material */
        <section className="secao-canal">
          <h4>Vídeo novo</h4>
          <div className="escolha-jeito" role="radiogroup" aria-label="Formato do vídeo novo">
            <label>
              <input type="radio" name={`formato-${canal.id}`} checked={formatoDinamico === "vertical"} onChange={() => setFormatoDinamico("vertical")} />
              <span><strong>Short</strong> em pé, 1080x1920, a 60 quadros quando a gravação tem 60</span>
            </label>
            <label>
              <input type="radio" name={`formato-${canal.id}`} checked={formatoDinamico === "longo"} onChange={() => setFormatoDinamico("longo")} />
              <span><strong>Vídeo longo</strong> deitado, em 4K ou 1440p pelo bruto, a 60 quadros</span>
            </label>
          </div>
          <span className="dica">Você manda a gameplay, a voz, a apresentadora, os sons e os emojis na aba Material (ou direto na pasta
            do vídeo), e o painel monta (etapas 6M a 9M). A marca do canal e os sons de sempre ficam na mídia comum do perfil.</span>
          <form className="linha" onSubmit={(e) => { e.preventDefault();
            criar({ titulo, jeito: "material", ...(formatoDinamico === "longo" ? { formato: "longo" as const } : {}) }, "material"); }}>
            <input className="entrada" value={titulo} onChange={(e) => setTitulo(e.target.value)} maxLength={120}
                   placeholder="Título do vídeo (ex.: Zelda Ocarina of Time nativo no PC)" />
            <button className="botao" disabled={enviando !== null || !titulo.trim()}><FolderUp size={14} /> Novo vídeo</button>
          </form>
        </section>
      )}
      {!dinamico && <section className="secao-canal">
        <h4>Vídeo novo</h4>
        <div className="escolha-jeito" role="radiogroup" aria-label="Como fazer o vídeo novo">
          <label>
            <input type="radio" name={`jeito-${canal.id}`} checked={jeito === "pauta"} onChange={() => setJeito("pauta")} />
            <span><strong>Com um título</strong> o painel escreve o roteiro a partir do canal modelo</span>
          </label>
          <label>
            <input type="radio" name={`jeito-${canal.id}`} checked={jeito === "material"} onChange={() => setJeito("material")} />
            <span><strong>Com o meu material</strong> você manda as gravações, áudios e fotos, e o painel monta (etapas 6M a 9M)</span>
          </label>
        </div>
        {canal.estilo === "mapa" && jeito === "pauta" && (  /* tarefa 116g: Short ou Longo, na hora de criar */
          <div className="escolha-jeito" role="radiogroup" aria-label="Formato do vídeo novo">
            <label>
              <input type="radio" name={`formato-mapa-${canal.id}`} checked={escolha.formato !== "longo"}
                     onChange={() => setEscolha({ ...escolha, formato: "" })} />
              <span><strong>Short</strong> em pé, no visual e na duração do canal</span>
            </label>
            <label>
              <input type="radio" name={`formato-mapa-${canal.id}`} checked={escolha.formato === "longo"}
                     onChange={() => setEscolha({ ...escolha, formato: "longo" })} />
              <span><strong>Vídeo longo</strong> deitado, feito em takes de uns 3 minutos, cada um com a sua aprovação</span>
            </label>
          </div>
        )}
        <form className="linha" onSubmit={(e) => { e.preventDefault(); criar({ titulo, jeito }, jeito === "material" ? "material" : "titulo"); }}>
          <input className="entrada" value={titulo} onChange={(e) => setTitulo(e.target.value)} maxLength={120}
                 placeholder={jeito === "material" ? "Título do vídeo (ex.: Minha viagem a Roma)"
                   : "Título do vídeo novo (ex.: Como Roma acabou com os piratas?)"} />
          <button className="botao" disabled={enviando !== null || !titulo.trim()}>
            {jeito === "material" ? <FolderUp size={14} /> : <Plus size={14} />} Novo vídeo
          </button>
        </form>
      </section>}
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

const ETAPAS_DO_MATERIAL = ["material", "decupagem", "quadro-chave-material", "montagem-material"];

/** O próximo passo do vídeo, numa linha no topo do Monitor (tarefa 40): a etapa em que ele está, como no cartão do
 *  canal, ou, no vídeo com ficha, o que falta dela. Só lê: as etapas continuam no Inspetor, como sempre. */
function ProximoPassoDoVideo({ video, aoMudar }: { video: Video; aoMudar: (temTexto: boolean) => void }) {
  const [texto, setTexto] = useState("");
  const carregar = useCallback(async () => {
    const [{ data: etapas }, ficha] = await Promise.all([
      api.GET("/api/videos/{video_id}/etapas", { params: { path: { video_id: video.id } } }),
      video.jeito === "material"
        ? api.GET("/api/videos/{video_id}/ficha", { params: { path: { video_id: video.id } } }).then((r) => r.data as ListaDaFicha | undefined)
        : Promise.resolve(undefined),
    ]);
    const atual = etapas?.find((e) => e.estado !== "concluida");
    let novo = "";
    if (atual && ficha && ficha.falta > 0 && ETAPAS_DO_MATERIAL.includes(atual.chave)) {
      const quais = ficha.itens.filter((i) => !i.tem).slice(0, 3).map((i) => (i.qualquer ? i.nome.replace(/^\((.*)\)\.\w+$/, "$1") : i.nome));
      const lista = quais.join(", ") + (ficha.falta > quais.length ? "…" : "");
      novo = atual.chave === "material"
        ? `Próximo: pôr o que falta da ficha (${lista}), na aba Material. Depois, rodar a 6M (Material).`
        : `Falta${ficha.falta > 1 ? "m" : ""} ${ficha.falta} arquivo${ficha.falta > 1 ? "s" : ""} da ficha (${lista}): ponha na aba Material, rode a 6M de novo e refaça a 7M (Decupagem), para ${ficha.falta > 1 ? "eles entrarem" : "ele entrar"} no vídeo.`;
    } else if (atual) {
      novo = proximoPasso({ ...video, etapa_atual: atual.nome, estado_atual: atual.estado });
    }
    setTexto(novo);
    aoMudar(!!novo);
  }, [video, aoMudar]);
  useEffect(() => { carregar(); }, [carregar]);
  useAoVivo(["etapa"], (e) => { if (e.dados.alvo_tipo === "video" && e.dados.alvo_id === video.id) carregar(); });
  // o que foi posto pelo Explorer conta quando a janela do painel volta a ter o foco
  useEffect(() => {
    window.addEventListener("focus", carregar);
    return () => window.removeEventListener("focus", carregar);
  }, [carregar]);
  return texto ? <p className="proximo-passo" title={texto}><ChevronRight size={13} /> {texto}</p> : null;
}

function AbaDaNarracao({ aba, setAba }: { aba: string; setAba: (a: "narracao") => void }) {
  return <button role="tab" aria-selected={aba === "narracao"} onClick={() => setAba("narracao")}>Narração</button>;
}

/** O que as etapas do vídeo produziram, em abas: o roteiro e o quadro-chave. */
function VideoNoMonitor({ video }: { video: Video }) {
  const [quadros, setQuadros] = useState<string[]>([]);
  const doMaterial = video.jeito === "material";
  const abaInicial = doMaterial ? "material" : "roteiro";  // tarefa 20: o vídeo feito com o meu material começa pela aba Material
  const [aba, setAba] = useState<"material" | "decupagem" | "roteiro" | "original" | "quadro-chave" | "narracao" | "video" | "pacote" | "metricas">(abaInicial);
  const carregar = useCallback(async () => {
    const { data } = await api.GET("/api/videos/{video_id}/quadros", { params: { path: { video_id: video.id } } });
    const nomes = data?.quadros ?? [];
    setQuadros((antes) => {
      if (nomes.length && !antes.length) setAba("quadro-chave");  // quadro novo: mostra na hora
      return nomes;
    });
  }, [video.id]);
  useEffect(() => { setAba(abaInicial); carregar(); }, [carregar, abaInicial]);
  useAoVivo(["etapa"], (e) => { if (e.dados.alvo_tipo === "video" && e.dados.alvo_id === video.id) carregar(); });
  const [comPasso, setComPasso] = useState(false);

  return (
    <div className={comPasso ? "video-monitor com-passo" : "video-monitor"}>
      <ProximoPassoDoVideo video={video} aoMudar={setComPasso} />
      <nav className="abas-monitor" role="tablist">
        {/* na ordem do trabalho: o original do canal modelo vem antes, e o roteiro é escrito a partir dele */}
        {doMaterial ? (
          <>
            <button role="tab" aria-selected={aba === "material"} onClick={() => setAba("material")} title="As suas gravações, áudios e fotos">Material</button>
            <button role="tab" aria-selected={aba === "decupagem"} onClick={() => setAba("decupagem")} title="O roteiro de edição da etapa 7M">Decupagem</button>
          </>
        ) : (
          <>
            <button role="tab" aria-selected={aba === "original"} onClick={() => setAba("original")} title="A história do vídeo do canal modelo, que o roteiro segue">Original</button>
            <button role="tab" aria-selected={aba === "roteiro"} onClick={() => setAba("roteiro")}>Roteiro</button>
          </>
        )}
        {/* tarefa 121: no vídeo narrado antes do quadro-chave, a Narração vem logo depois do Roteiro */}
        {!doMaterial && video.narra_antes && <AbaDaNarracao aba={aba} setAba={setAba} />}
        <button role="tab" aria-selected={aba === "quadro-chave"} onClick={() => setAba("quadro-chave")}>
          Quadro-chave{quadros.length ? ` (${quadros.length})` : ""}
        </button>
        {!doMaterial && !video.narra_antes && <AbaDaNarracao aba={aba} setAba={setAba} />}
        <button role="tab" aria-selected={aba === "video"} onClick={() => setAba("video")}>Vídeo</button>
        <button role="tab" aria-selected={aba === "pacote"} onClick={() => setAba("pacote")}>Pacote</button>
        <button role="tab" aria-selected={aba === "metricas"} onClick={() => setAba("metricas")}>Métricas</button>
      </nav>
      {aba === "material" ? <MaterialDoVideo video={video} /> : aba === "decupagem" ? <DecupagemDoVideo video={video} /> : aba === "roteiro" ? <TextoDoVideo key="roteiro" video={video} qual="roteiro" /> : aba === "original" ? <TextoDoVideo key="original" video={video} qual="original" /> : aba === "narracao" ? <PartesDaNarracao video={video} /> :
       aba === "video" ? <PlayerDoVideo video={video} /> : aba === "pacote" ? <PacoteDePublicacao video={video} /> :
       aba === "metricas" ? <MetricasDoVideoPublicado video={video} /> : quadros.length ? (
        <div className="area-corpo quadro-chave-corpo">
          <div className="quadros">
            {quadros.map((q) => (
              <figure key={q}>
                <img src={urlDeMidia(`/api/videos/${video.id}/quadros/${encodeURIComponent(q)}`)} alt={`Quadro ${q}`} loading="lazy" />
                <figcaption>{segundosDoQuadro(q)}</figcaption>
              </figure>
            ))}
          </div>
          {/* tarefa 122g: todos os quadros da revisão, com os marcados e a correção só das cenas escolhidas */}
          {!doMaterial && <QuadrosDaRevisao video={video} />}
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

/** Abaixo do vídeo, discreto como num editor: o tempo exato, passos de 0,1 s e marcas para pedir o ajuste
 *  (pedido do Wedson em 08/11: "não consigo pegar o minuto/segundo exato do que quero ajustar"). */
function MarcadorDeTempo({ video, chave }: { video: React.RefObject<HTMLVideoElement | null>; chave: string }) {
  const [agora, setAgora] = useState(0);
  const [total, setTotal] = useState(0);
  const [marcas, setMarcas] = useState<number[]>([]);
  const [copiado, setCopiado] = useState("");
  useEffect(() => {
    setMarcas([]); setAgora(0); setTotal(0);
    const v = video.current;
    if (!v) return;
    let quadro = 0;
    const ler = () => { setAgora(v.currentTime); if (Number.isFinite(v.duration)) setTotal(v.duration); };
    const seguir = () => { ler(); if (!v.paused) quadro = requestAnimationFrame(seguir); };
    const eventos = ["loadedmetadata", "timeupdate", "seeked", "pause"] as const;
    eventos.forEach((e) => v.addEventListener(e, ler));
    v.addEventListener("play", seguir);
    ler();
    return () => { cancelAnimationFrame(quadro); eventos.forEach((e) => v.removeEventListener(e, ler)); v.removeEventListener("play", seguir); };
  }, [video, chave]);

  // sempre o tempo do próprio vídeo (o da tela chega depois do pulo, e cliques rápidos se perderiam)
  const ir = (s: number) => {
    const v = video.current;
    if (!v) return;
    v.pause();
    v.currentTime = Math.min(Math.max(0, s), Number.isFinite(v.duration) ? v.duration : s);
    setAgora(v.currentTime);
  };
  const passo = (delta: number) => { const v = video.current; if (v) ir(Math.round((v.currentTime + delta) * 10) / 10); };
  const copiar = async (texto: string, aviso: string) => {
    try { await navigator.clipboard.writeText(texto); setCopiado(aviso); } catch { setCopiado("Não consegui copiar"); }
    setTimeout(() => setCopiado(""), 2000);
  };
  const marcar = () => {
    const s = Math.round((video.current?.currentTime ?? agora) * 10) / 10;
    setMarcas((m) => (m.includes(s) ? m : [...m, s].sort((a, b) => a - b)));
    copiar(`aos ${tempo(s)}`, `"aos ${tempo(s)}" copiado: cole no pedido de ajuste`);
  };

  return (
    <div className="marcador-de-tempo">
      <div className="linha-do-tempo">
        <button className="botao icone mini" title="Voltar 0,1 s" onClick={() => passo(-0.1)}><ChevronLeft size={14} /></button>
        <span className="numeros tempo-atual" title="Minuto, segundo e décimo">{tempo(agora)}</span>
        <span className="numeros tempo-total">/ {tempo(total)}</span>
        <button className="botao icone mini" title="Avançar 0,1 s" onClick={() => passo(0.1)}><ChevronRight size={14} /></button>
        <button className="botao mini-texto" title="Guarda este ponto e copia o tempo para colar no pedido de ajuste" onClick={marcar}>
          <Bookmark size={12} /> Marcar
        </button>
      </div>
      {marcas.length > 0 && (
        <div className="marcas">
          {marcas.map((s) => (
            <span key={s} className="marca-de-tempo">
              <button className="numeros" title="Ir para este ponto" onClick={() => ir(s)}>{tempo(s)}</button>
              <button title="Tirar a marca" aria-label={`Tirar a marca ${tempo(s)}`} onClick={() => setMarcas((m) => m.filter((x) => x !== s))}><X size={11} /></button>
            </span>
          ))}
          <button className="botao mini-texto" onClick={() => copiar(marcas.map((s) => `aos ${tempo(s)}`).join(", "), "Marcas copiadas: cole no pedido de ajuste")}>
            <ClipboardCopy size={12} /> Copiar marcas
          </button>
        </div>
      )}
      {copiado && <span className="dica">{copiado}</span>}
    </div>
  );
}

function PlayerDoVideo({ video }: { video: Video }) {
  const elemento = useRef<HTMLVideoElement>(null);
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
      <p className="dica">{qual === "previa" ? "Prévia rápida para conferir o ritmo. O final em 1080p ainda está montando." : "Vídeo final em 1080p."}</p>
      <div className="player-e-conferencia">
        <div className="player-com-tempo">
          <video key={`${qual}-${versao}`} ref={elemento} controls preload="metadata"
                 src={urlDeMidia(`/api/videos/${video.id}/video${qual === "previa" ? "?previa=true" : ""}`)} />
          <MarcadorDeTempo video={elemento} chave={`${video.id}-${qual}-${versao}`} />
        </div>
        {qual === "final" && <ConferenciaDoVideo video={video} versao={versao} />}
      </div>
      {qual === "final" && <VersoesDeGancho video={video} />}
      {qual === "final" && <VersaoEmIngles video={video} onde="final" />}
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

/** Um texto da pasta do vídeo no Monitor: o roteiro ou a legenda do original do canal modelo (tarefa 28), para comparar. */
function TextoDoVideo({ video, qual }: { video: Video; qual: "roteiro" | "original" }) {
  const [texto, setTexto] = useState<string | null>(null);
  const [rascunho, setRascunho] = useState<string | null>(null);  // editando o roteiro na tela (pedido do Wedson em 08/11)
  const [erro, setErro] = useState("");
  const [salvando, setSalvando] = useState(false);
  const carregar = useCallback(async () => {
    const { data, response } = qual === "roteiro"
      ? await api.GET("/api/videos/{video_id}/roteiro", { params: { path: { video_id: video.id } }, parseAs: "text" })
      : await api.GET("/api/videos/{video_id}/original", { params: { path: { video_id: video.id } }, parseAs: "text" });
    setTexto(response.ok ? (data as unknown as string) : null);
  }, [video.id, qual]);
  useEffect(() => { setTexto(null); setRascunho(null); setErro(""); carregar(); }, [carregar]);
  useAoVivo(["etapa"], (e) => { if (e.dados.alvo_id === video.id && rascunho === null) carregar(); });

  const salvar = async () => {
    if (rascunho === null) return;
    setSalvando(true); setErro("");
    const r = await fetch(`/api/videos/${video.id}/roteiro`, {
      method: "PUT", headers: { "X-Tavares-Token": token, "Content-Type": "text/plain; charset=utf-8" }, body: rascunho });
    setSalvando(false);
    if (!r.ok) { setErro(mensagemDeErro(await r.json().catch(() => undefined))); return; }
    setRascunho(null);
    carregar();
  };

  if (qual === "roteiro" && rascunho !== null) {
    return (
      <div className="area-corpo editor-de-roteiro">
        <p className="dica">Ao salvar, a versão anterior vai para versoes/ e o Roteiro volta a esperar a sua aprovação. O que já rodou
          depois dele (feito com o roteiro antigo) fica para rodar de novo.</p>
        <textarea className="entrada area-texto" value={rascunho} onChange={(e) => setRascunho(e.target.value)} autoFocus
                  aria-label="Roteiro" spellCheck />
        {erro && <p className="erro-texto">{erro}</p>}
        <div className="acoes">
          <button className="botao" onClick={() => { setRascunho(null); setErro(""); }} disabled={salvando}>Cancelar</button>
          <button className="botao principal" onClick={salvar} disabled={salvando || !rascunho.trim()}><Check size={14} /> Salvar roteiro</button>
        </div>
      </div>
    );
  }
  return texto ? (
    <div className="area-corpo documento">
      {qual === "roteiro" && (
        <div className="linha"><button className="botao" onClick={() => setRascunho(texto)} title="Corrigir o roteiro aqui mesmo">
          <FileText size={14} /> Editar</button></div>
      )}
      <pre>{texto}</pre>
    </div>
  ) : (
    <div className="vazio">
      <ScrollText size={40} />
      <strong>{doisDigitos(video.numero)} · {video.titulo}</strong>
      <span>{qual === "roteiro" ? "O roteiro aparece aqui quando a etapa Roteiro terminar. Rode a etapa no Inspetor, ou escreva o seu."
        : "O original do canal modelo aparece aqui quando o roteiro de um vídeo criado de uma pauta roda: o painel acha o vídeo de lá pelo título e guarda a legenda."}</span>
      {qual === "roteiro" && <button className="botao" onClick={() => setRascunho("")}><FileText size={14} /> Escrever o meu roteiro</button>}
    </div>
  );
}

/* ------------------------------------------------------------------ Inspetor */

function link(modelo: string) {
  if (/^https?:\/\//.test(modelo)) return modelo;
  if (modelo.startsWith("@")) return `https://www.youtube.com/${modelo}`;
  return null;
}

type PropsInspetor = { canal: Canal | null; video: Video | null; estilos: Estilo[]; semTopo?: boolean; aoMudarCanal?: (c: Canal) => void };

/** Na etapa 10, a parada para ouvir uma parte da narração vem antes do vídeo: aprovar ali é seguir para a montagem. */
function rotuloDeAprovar(e: Etapa): string {
  if (e.chave === "metricas") return "Aprovar a nova skill";
  if (e.chave === "pautas") return "Terminei de escolher";
  if (e.chave !== "ajustes") return "Aprovar";
  return e.mensagem?.startsWith("Confira de ouvido") ? "Aprovar a narração e montar" : "Aprovar vídeo final";
}

/** Pergunta do Claude esperando resposta neste vídeo ou canal (pelas etapas dele): a aba Conversa ganha o aviso, e abre
 *  sozinha quando ele pergunta. */
function usePerguntaNoAlvo(alvo: { tipo: "video" | "canal"; id: number } | null, aoPerguntar: () => void) {
  const [tem, setTem] = useState(false);
  const chave = alvo ? `${alvo.tipo}-${alvo.id}` : "";
  const atual = useRef(chave);
  atual.current = chave;
  const carregar = useCallback(async () => {
    if (!alvo) { setTem(false); return; }
    const { data } = await lerEtapas(alvo);
    if (atual.current === chave) setTem(!!data?.some((e) => e.estado === "esperando_resposta"));  // atrasada de outro não vale
  }, [chave]);  // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { setTem(false); carregar(); }, [carregar]);
  useAoVivo(["etapa"], (e) => { if (alvo && e.dados.alvo_tipo === alvo.tipo && e.dados.alvo_id === alvo.id) carregar(); });
  useAoVivo(["pergunta"], (e) => {
    const daqui = alvo?.tipo === "video" ? e.dados.video_id === alvo.id : !!alvo && e.dados.video_id == null && e.dados.canal_id === alvo.id;
    if (daqui) { carregar(); aoPerguntar(); }
  });
  return tem;
}

export function Inspetor({ canal, video, estilos, semTopo = false, aoMudarCanal }: PropsInspetor) {
  const [aba, setAba] = useState<"detalhes" | "etapas" | "conversa">("detalhes");
  const emAcao = useRef(false);  // uma janela aberta nas Etapas (reprovar, confirmar a voz): a aba não troca sozinha
  const alvo: AlvoDasEtapas | null = video ? { tipo: "video", id: video.id, numero: video.numero, titulo: video.titulo, pasta: video.pasta }
    : canal ? { tipo: "canal", id: canal.id, numero: canal.numero, titulo: canal.nome, pasta: canal.pasta } : null;
  const perguntaEsperando = usePerguntaNoAlvo(alvo, () => { if (!emAcao.current) setAba("conversa"); });
  const item = video ? { tipo: "videos" as const, id: video.id } : canal ? { tipo: "canais" as const, id: canal.id } : null;
  useEffect(() => { if (video && aba === "etapas") setAba("detalhes"); }, [video, aba]);
  return (
    <Area nome="Inspetor" classe="inspetor" semTopo={semTopo}>
      {item ? (
        <div className="video-monitor">
          <nav className="abas-monitor" role="tablist">
            <button role="tab" aria-selected={aba === "detalhes"} onClick={() => setAba("detalhes")}>{video ? "Etapas" : "Canal"}</button>
            {!video && <button role="tab" aria-selected={aba === "etapas"} onClick={() => setAba("etapas")}>Etapas</button>}
            <button role="tab" aria-selected={aba === "conversa"} onClick={() => setAba("conversa")}
                    title={perguntaEsperando ? "O Claude fez perguntas: responda na Conversa" : undefined}>
              <MessageCircle size={13} /> Conversa
              {perguntaEsperando && <span className="ponto" aria-label="pergunta esperando" />}
            </button>
          </nav>
          {aba === "conversa" ? <ConversaDoItem item={item.tipo} id={item.id} />
            : alvo && (video || aba === "etapas") ? <EtapasDoItem alvo={alvo} canal={canal} aoConversar={() => setAba("conversa")} emAcao={emAcao} />
            : canal && <DetalhesDoCanal canal={canal} estilos={estilos} aoMudar={aoMudarCanal} />}
        </div>
      ) : (
        <div className="vazio">
          <ListChecks size={32} />
          <span>As etapas, aprovações e a conversa com o Claude do item escolhido aparecem aqui.</span>
        </div>
      )}
    </Area>
  );
}

function DetalhesDoCanal({ canal, estilos, aoMudar }: { canal: Canal; estilos: Estilo[]; aoMudar?: (c: Canal) => void }) {
  const [erro, setErro] = useState("");
  const [tipo, setTipo] = useState(canal.tipo_imagem ?? "");
  useEffect(() => { setTipo(canal.tipo_imagem ?? ""); }, [canal.id, canal.tipo_imagem]);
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
        {canal.estilo === "mapa" && (
          <>
            <dt>Visual do mapa</dt>
            <dd>
              <select className="entrada" value={canal.tema_mapa ?? "pergaminho"} aria-label="Visual do mapa do canal" onChange={async (e) => {
                const tema = e.target.value as "pergaminho" | "satelite" | "atlas" | "atlas2";
                const { data, error } = await api.PUT("/api/canais/{canal_id}/tema-do-mapa", { params: { path: { canal_id: canal.id } }, body: { tema } });
                if (error || !data) setErro(mensagemDeErro(error)); else { setErro(""); aoMudar?.(data); }
              }}>
                {opcoesDeVisual(canal.tema_mapa).map((v) => <option key={v} value={v}>{DESCRICAO_DO_VISUAL[v]}</option>)}
              </select>
              <span className="dica"> Vale do próximo quadro-chave em diante.</span>
            </dd>
          </>
        )}
        {canal.formato === "vertical" && (
          <>
            <dt>Duração do Short</dt>
            <dd>
              <select className="entrada" value={String(canal.duracao_short ?? 60)} aria-label="Duração do Short do canal" onChange={async (e) => {
                const segundos = Number(e.target.value) as 60 | 90 | 100;
                const { data, error } = await api.PUT("/api/canais/{canal_id}/duracao-do-short", { params: { path: { canal_id: canal.id } }, body: { segundos } });
                if (error || !data) setErro(mensagemDeErro(error)); else { setErro(""); aoMudar?.(data); }
              }}>
                <option value="60">{nomeDaDuracao(60, canal.tema_mapa)}</option>
                <option value="90">{nomeDaDuracao(90, canal.tema_mapa)}</option>
                <option value="100">{nomeDaDuracao(100, canal.tema_mapa)}</option>
              </select>
              <span className="dica"> Vale do próximo roteiro em diante.</span>
            </dd>
          </>
        )}
        {canal.estilo === "documentario" && (
          <>
            <dt>Imagens</dt>
            <dd>
              <select className="entrada" value={tipo} aria-label="Tipo de imagem do canal" onChange={async (e) => {
                const novo = e.target.value as "pintura" | "gravura" | "foto";
                const { data, error } = await api.PUT("/api/canais/{canal_id}/tipo-imagem", { params: { path: { canal_id: canal.id } }, body: { tipo_imagem: novo } });
                if (error || !data) setErro(mensagemDeErro(error)); else { setTipo(novo); aoMudar?.(data); }
              }}>
                {!tipo && <option value="">Escolha o tipo (o quadro-chave precisa)</option>}
                <option value="pintura">Pintura</option>
                <option value="gravura">Gravura</option>
                <option value="foto">Foto</option>
              </select>
            </dd>
          </>
        )}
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
      <CanalEmIngles canal={canal} />
    </div>
  );
}

/** O vídeo (etapas 6 a 12) ou o canal (etapas 3 a 5, tarefa 13) cujas etapas o Inspetor mostra. */
type AlvoDasEtapas = { tipo: "video" | "canal"; id: number; numero: number; titulo: string; pasta: string };

async function lerEtapas(alvo: { tipo: "video" | "canal"; id: number }) {
  return alvo.tipo === "video"
    ? api.GET("/api/videos/{video_id}/etapas", { params: { path: { video_id: alvo.id } } })
    : api.GET("/api/canais/{canal_id}/etapas", { params: { path: { canal_id: alvo.id } } });
}

function EtapasDoItem({ alvo, canal, aoConversar, emAcao }: {
  alvo: AlvoDasEtapas; canal: Canal | null; aoConversar: () => void; emAcao: React.MutableRefObject<boolean>;
}) {
  const [etapas, setEtapas] = useState<Etapa[]>([]);
  const [erro, setErro] = useState("");
  const [reprovando, setReprovando] = useState<Etapa | null>(null);
  const [narrando, setNarrando] = useState<Etapa | null>(null);
  const [refazendo, setRefazendo] = useState<Etapa | null>(null);  // 12/11: o Refazer com o visual e a duração do vídeo
  const fila = useFila();
  const rodandoAqui = fila?.itens.find((i) => i.estado === "rodando" && etapas.some((e) => e.id === i.etapa_id));
  emAcao.current = !!(reprovando || narrando || refazendo);
  useEffect(() => () => { emAcao.current = false; }, [emAcao]);

  const carregar = useCallback(async () => {
    const { data } = await lerEtapas(alvo);
    setEtapas(data ?? []);
  }, [alvo.tipo, alvo.id]);  // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { setEtapas([]); carregar(); }, [carregar]);
  useAoVivo(["etapa"], (e) => { if (e.dados.alvo_tipo === alvo.tipo && e.dados.alvo_id === alvo.id) carregar(); });

  const acao = async (etapa: Etapa, qual: "rodar" | "aprovar" | "refazer" | "manter") => {
    setErro("");
    const { error } = await api.POST(`/api/etapas/{etapa_id}/${qual}`, { params: { path: { etapa_id: etapa.id } } });
    if (error) setErro(mensagemDeErro(error));
    carregar();
  };

  return (
    <div className="area-corpo detalhes">
      <h3>{doisDigitos(alvo.numero)} · {alvo.titulo}</h3>
      <div className="acoes-etapa">
        <button className="botao" onClick={async () => setErro((await abrirPasta(alvo.pasta)) ?? "")}><FolderOpen size={14} /> Abrir pasta</button>
        {rodandoAqui ? (
          <button className="botao principal" title="Abre um terminal com o que a IA está fazendo nesta etapa, ao vivo" onClick={async () => {
            const { error } = await api.POST("/api/fila/{item_id}/acompanhar", { params: { path: { item_id: rodandoAqui.id } } });
            setErro(error ? mensagemDeErro(error) : "");
          }}><SquareTerminal size={14} /> Acompanhar ao vivo</button>
        ) : (
          <button className="botao" title="Abre uma conversa nova do Claude Code nesta pasta, na conta livre da vez (para ver uma etapa rodando, use Acompanhar ao vivo)" onClick={async () => {
            const { error } = alvo.tipo === "video"
              ? await api.POST("/api/videos/{video_id}/terminal", { params: { path: { video_id: alvo.id } } })
              : await api.POST("/api/canais/{canal_id}/terminal", { params: { path: { canal_id: alvo.id } } });
            setErro(error ? mensagemDeErro(error) : "");
          }}><SquareTerminal size={14} /> Abrir no terminal</button>
        )}
      </div>
      <AvisoDeFilaPausada videoId={alvo.tipo === "video" ? alvo.id : undefined} />
      {erro && <p className="erro-texto">{erro}</p>}
      <ol className="etapas">
        {etapas.map((e) => (
          <li key={e.id} className={`etapa trabalho-${e.trabalho}`}>
            <div className="etapa-topo">
              <span className="numero numeros">{e.rotulo || e.numero}</span>
              <strong className="texto-cortado">{e.nome}</strong>
              <SeloDeEstado estado={e.estado} />
            </div>
            {e.mensagem && e.estado === "falhou" && <p className="erro-texto">{e.mensagem}</p>}
            {e.mensagem && ["esperando_conta", "esperando_aprovacao"].includes(e.estado) && <p className="dica">{e.mensagem}</p>}
            {e.chave === "pautas" && e.estado === "esperando_aprovacao" && (
              <p className="dica">Aprove ou descarte cada pauta em "Pautas para aprovar", no Monitor do canal. Aqui, aprovar encerra o lote.</p>
            )}
            {e.chave === "pautas" && e.estado === "pronta" && (
              <p className="dica">Antes de cada lote, o painel confere o que o canal modelo postou por último.</p>
            )}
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
                  <button className="botao principal" onClick={aoConversar} title="As perguntas ficam na Conversa do vídeo">
                    <MessageCircleQuestion size={14} /> Responder perguntas
                  </button>
                )}
                {e.estado === "esperando_resposta" && e.pode_manter && (  /* tarefa 96 */
                  <button className="botao" onClick={() => acao(e, "manter")}
                          title="Aprova o resultado de agora sem responder às perguntas: nada roda de novo e a etapa seguinte é liberada">
                    <Check size={14} /> Manter como está e aprovar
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
                    <button className="botao" onClick={aoConversar} title="Tire dúvidas com o Claude e peça a correção pela conversa">
                      <MessageCircle size={14} /> Conversar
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
                  <button className="botao" title="Guarda a versão atual em versoes/ e roda de novo"
                          onClick={() => (alvo.tipo === "video" && canal && refazComEscolha(e, canal) ? setRefazendo(e) : acao(e, "refazer"))}>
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
      {refazendo && canal && <RefazerComEscolha etapa={refazendo} canal={canal} videoId={alvo.id}
                                                aoFechar={() => { setRefazendo(null); carregar(); }} />}
    </div>
  );
}

/* 12/11, pedido do Wedson: o visual e a duração escolhidos só para um vídeo, na hora de criar ou de refazer. Vazio ("")
   é o padrão do canal, como sempre foi; o canal e os outros vídeos não mudam. */
type Visual = "pergaminho" | "satelite" | "atlas" | "atlas2";
type Escolha = { visual: Visual | ""; duracao: "" | "60" | "90" | "100"; formato?: "" | "longo" };  // tarefa 100: o longo deitado
const ESCOLHA_DO_CANAL: Escolha = { visual: "", duracao: "", formato: "" };
const NOME_DO_VISUAL: Record<Visual, string> = { pergaminho: "Pergaminho (ilustrado)", satelite: "Satélite (realista)",
  atlas: "Atlas antigo (mapa plano)", atlas2: "Atlas" };
/* Tarefa 116g (15/11, pedido do Wedson: "pergaminho eu sei qual que é, satélite eu também. Mas os atlas, junte todos em um
   só"): três visuais na tela. O Atlas é o Atlas 2.0 com o modo história; o Atlas antigo só aparece no canal que ainda usa. */
const DESCRICAO_DO_VISUAL: Record<Visual, string> = {
  pergaminho: "Pergaminho (ilustrado)",
  satelite: "Satélite (realista, o mundo inteiro)",
  atlas: "Atlas antigo (mapa plano, o de antes)",
  atlas2: "Atlas (países pintados num globo, no molde do Isso Virou História; a montagem leva mais tempo)",
};
const opcoesDeVisual = (atual?: string | null): Visual[] =>
  atual === "atlas" ? ["pergaminho", "satelite", "atlas2", "atlas"] : ["pergaminho", "satelite", "atlas2"];
/** O nome da duração do Short. Tarefa 117b: no Atlas, o painel mede o roteiro em tempo (as sílabas e as pausas do molde),
 *  e não em palavras; nos outros visuais, o limite continua em palavras. */
const nomeDaDuracao = (segundos?: number | null, visual?: string | null) => {
  const nome = segundos === 90 ? "1 minuto e meio" : segundos === 100 ? "1 minuto e 40" : "1 minuto";
  if (visual === "atlas2") return `${nome} (medido em tempo de fala, com as pausas)`;
  return `${nome} (até ${segundos === 90 ? 225 : segundos === 100 ? 250 : 150} palavras de fala)`;
};
const temEscolha = (canal: Canal) => (canal.estilo === "mapa" || canal.formato === "vertical") && canal.estilo !== "dinamico";
const corpoDaEscolha = (e: Escolha) => ({ visual: e.visual || null, duracao: e.duracao ? (Number(e.duracao) as 60 | 90 | 100) : null });
/** O Refazer que pergunta: o roteiro (visual e duração) e o quadro-chave (visual) de um vídeo de mapa ou vertical. */
const refazComEscolha = (e: Etapa, canal: Canal) =>
  (e.chave === "roteiro" && temEscolha(canal)) || (e.chave === "quadro-chave" && canal.estilo === "mapa");

function SeletoresDoVideo({ canal, escolha, aoMudar, soVisual = false, comFormato = false }: {
  canal: Canal; escolha: Escolha; aoMudar: (e: Escolha) => void; soVisual?: boolean; comFormato?: boolean;
}) {
  const doCanal = NOME_DO_VISUAL[(canal.tema_mapa ?? "pergaminho") as Visual] ?? "Pergaminho (ilustrado)";
  const longo = comFormato && escolha.formato === "longo";
  return (
    <div className="linha escolha-do-video">
      {comFormato && canal.estilo === "mapa" && (  /* tarefa 100, o 3.0 */
        <label>Formato{" "}
          <select className="entrada" value={escolha.formato ?? ""} aria-label="Formato deste vídeo"
                  onChange={(e) => aoMudar({ ...escolha, formato: e.target.value as Escolha["formato"] })}>
            <option value="">Padrão do canal ({canal.formato === "vertical" ? "Short, em pé" : "o do canal"})</option>
            <option value="longo">Longo (deitado, em takes, no Atlas 2.0)</option>
          </select>
        </label>
      )}
      {longo && (
        <span className="dica">O vídeo longo sai deitado, no Atlas 2.0, feito em takes de uns 3 minutos: cada take passa pela
          sua aprovação antes do seguinte começar, e no fim o painel junta tudo.</span>
      )}
      {!longo && canal.estilo === "mapa" && (
        <label>Visual{" "}
          <select className="entrada" value={escolha.visual} aria-label="Visual do mapa deste vídeo"
                  onChange={(e) => aoMudar({ ...escolha, visual: e.target.value as Escolha["visual"] })}>
            <option value="">Padrão do canal ({doCanal})</option>
            {opcoesDeVisual(canal.tema_mapa).map((v) => <option key={v} value={v}>{DESCRICAO_DO_VISUAL[v]}</option>)}
          </select>
        </label>
      )}
      {!longo && !soVisual && canal.formato === "vertical" && (
        <label>Duração{" "}
          <select className="entrada" value={escolha.duracao} aria-label="Duração deste vídeo"
                  onChange={(e) => aoMudar({ ...escolha, duracao: e.target.value as Escolha["duracao"] })}>
            <option value="">Padrão do canal ({nomeDaDuracao(canal.duracao_short, escolha.visual || canal.tema_mapa)})</option>
            <option value="60">{nomeDaDuracao(60, escolha.visual || canal.tema_mapa)}</option>
            <option value="90">{nomeDaDuracao(90, escolha.visual || canal.tema_mapa)}</option>
            <option value="100">{nomeDaDuracao(100, escolha.visual || canal.tema_mapa)}</option>
          </select>
        </label>
      )}
    </div>
  );
}

function RefazerComEscolha({ etapa, canal, videoId, aoFechar }: { etapa: Etapa; canal: Canal; videoId: number; aoFechar: () => void }) {
  const [escolha, setEscolha] = useState<Escolha | null>(null);
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);
  useEffect(() => {  // começa na escolha atual do vídeo
    api.GET("/api/canais/{canal_id}/videos", { params: { path: { canal_id: canal.id } } }).then(({ data }) => {
      const v = data?.find((x) => x.id === videoId);
      setEscolha({ visual: (v?.tema_proprio ?? "") as Escolha["visual"],
                   duracao: (v?.duracao_propria ? String(v.duracao_propria) : "") as Escolha["duracao"] });
    });
  }, [canal.id, videoId]);
  const soVisual = etapa.chave === "quadro-chave";  // a duração muda o texto: só o Refazer do roteiro a usa
  const refazer = async () => {
    if (!escolha) return;
    setEnviando(true); setErro("");
    const { error } = await api.PUT("/api/videos/{video_id}/escolha", { params: { path: { video_id: videoId } }, body: corpoDaEscolha(escolha) });
    const feito = error ? { error } : await api.POST("/api/etapas/{etapa_id}/refazer", { params: { path: { etapa_id: etapa.id } } });
    setEnviando(false);
    if (feito.error) setErro(mensagemDeErro(feito.error)); else aoFechar();
  };
  return (
    <Janela titulo={`Refazer: ${etapa.nome}`} aoFechar={aoFechar}>
      <div className="formulario-janela">
        {escolha ? <SeletoresDoVideo canal={canal} escolha={escolha} aoMudar={setEscolha} soVisual={soVisual} />
          : <p className="dica">Carregando…</p>}
        <p className="dica">Vale só para este vídeo; o canal e os outros vídeos não mudam. A versão atual fica guardada em versoes/.
          {soVisual ? " Para mudar também a duração, refaça a partir do Roteiro." : ""}</p>
        {erro && <p className="erro-texto">{erro}</p>}
        <div className="acoes">
          <button type="button" className="botao" onClick={aoFechar}>Cancelar</button>
          <button type="button" className="botao principal" disabled={!escolha || enviando} onClick={refazer}>
            <RotateCcw size={14} /> Refazer
          </button>
        </div>
      </div>
    </Janela>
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

/* ------------------------------------------------------------------ Fila */

export function useFila() {
  const [fila, setFila] = useState<SituacaoDaFila | null>(null);
  const carregar = useCallback(async () => {
    const { data } = await api.GET("/api/fila", { params: doPerfilAberto() });  // tarefa 114: a pausa é a do perfil aberto
    if (data) setFila(data);
  }, []);
  useEffect(() => { carregar(); }, [carregar]);
  useAoVivo(["fila", "etapa"], () => { carregar(); });
  return fila;
}

export function Fila({ fila: filaInteira, video = null, canal = null, semTopo = false }: {
  fila: SituacaoDaFila | null; video?: Video | null; canal?: Canal | null; semTopo?: boolean;
}) {
  // com um vídeo (ou canal) escolhido, só os blocos dele (pedido do Wedson em 08/11); "Ver todos" mostra a fila inteira
  const [todos, setTodos] = useState(false);
  useEffect(() => { setTodos(false); }, [video?.id, canal?.id]);
  const recorte = video ? { nome: "deste vídeo", pega: (i: ItemDaFila) => i.video_id === video.id }
    : canal ? { nome: "deste canal", pega: (i: ItemDaFila) => i.canal_id === canal.id } : null;
  const fila = filaInteira && recorte && !todos ? { ...filaInteira, itens: filaInteira.itens.filter(recorte.pega) } : filaInteira;
  const [log, setLog] = useState<ItemDaFila | null>(null);
  const [escolhido, setEscolhido] = useState<number | null>(null);
  const [andamento, setAndamento] = useState<Record<number, string>>({});
  const [progresso, setProgresso] = useState<Record<number, { feito: number; total: number; falta_s?: number }>>({});
  useAoVivo(["log"], (e) => setAndamento((a) => ({ ...a, [e.dados.item as number]: String(e.dados.texto) })));
  useAoVivo(["progresso"], (e) => setProgresso((p) => ({ ...p, [e.dados.item as number]: e.dados as { feito: number; total: number; falta_s?: number } })));
  // tarefa 124: com um vídeo aberto, o Retomar roda só ele; o Pausar continua o mesmo (termina a etapa e nada mais começa)
  const soOutro = (id?: number | null) => filaInteira?.so_video != null && id !== filaInteira.so_video;
  const doVideo = video && !todos ? video : null;  // "Ver todos" volta ao botão da fila inteira
  const parado = !!filaInteira?.pausada || (doVideo ? soOutro(doVideo.id) : filaInteira?.so_video != null);
  const alternar = () => (parado ? retomarFila(doVideo?.id) : api.POST("/api/fila/pausar", { params: doPerfilAberto() }));
  const [erroDoBloco, setErroDoBloco] = useState<Record<number, string>>({});
  // só o bloco mais novo de cada etapa pode tentar de novo (os antigos ficam como histórico)
  const ultimoDaEtapa = ultimosDasEtapas(fila);
  const tentarDeNovo = async (i: ItemDaFila) => {
    const { error } = await api.POST("/api/etapas/{etapa_id}/rodar", { params: { path: { etapa_id: i.etapa_id } } });
    setErroDoBloco((e) => ({ ...e, [i.id]: error ? mensagemDeErro(error) : "" }));
  };
  const tirarDaLinha = async (i: ItemDaFila) => {
    const { error } = await api.DELETE("/api/fila/{item_id}", { params: { path: { item_id: i.id } } });
    if (error) setErroDoBloco((e) => ({ ...e, [i.id]: mensagemDeErro(error) }));
    else if (escolhido === i.id) setEscolhido(null);
  };
  const acompanhar = async (i: ItemDaFila) => {
    const { error } = await api.POST("/api/fila/{item_id}/acompanhar", { params: { path: { item_id: i.id } } });
    setErroDoBloco((e) => ({ ...e, [i.id]: error ? mensagemDeErro(error) : "" }));
  };
  const bloco = fila?.itens.find((i) => i.id === escolhido);
  const situacao = bloco ? situacaoDoBloco(bloco, ultimoDaEtapa.get(bloco.etapa_id) === bloco.id, !!fila?.pausada, andamento[bloco.id],
                                           soOutro(bloco.video_id))
    : situacaoDaFila(fila, andamento);
  return (
    <Area nome="Fila" classe="fila" semTopo={semTopo} extras={
      <>
        <div className="legenda-fila">
          <span><i style={{ background: "var(--fila-claude)" }} />Claude</span>
          <span><i style={{ background: "var(--fila-voz)" }} />Voz</span>
          <span><i style={{ background: "var(--fila-render)" }} />Montagem</span>
        </div>
        {recorte && (
          <button className="botao mini-texto" onClick={() => setTodos(!todos)}
                  title={todos ? `Mostra só os blocos ${recorte.nome}` : "Mostra a fila inteira, de todos os vídeos"}>
            {todos ? `Só ${recorte.nome}` : "Ver todos"}
          </button>
        )}
        <p className={`situacao-fila tom-${situacao.tom}`} title={situacao.texto} aria-live="polite">
          {bloco && <button className="botao icone mini" title="Voltar ao resumo da Fila" onClick={() => setEscolhido(null)}><X size={12} /></button>}
          <span className="texto-cortado">{situacao.texto}</span>
        </p>
        <button className={parado ? "botao principal" : "botao"} onClick={alternar} disabled={!fila}
                title={!parado ? "Pausa depois do que está rodando: a etapa termina, nada se perde, e nada mais começa sozinho"
                  : doVideo ? "Roda só este vídeo, e as próximas etapas dele. Os outros vídeos esperam até você retomar cada um."
                  : "Retoma o que está na fila, de todos os vídeos, e as etapas que esperam conta do Claude. Etapa que falhou volta pelo Tentar de novo, no bloco dela."}>
          {parado ? <><Play size={14} /> {doVideo ? "Retomar este vídeo" : "Retomar"}</> : <><Pause size={14} /> Pausar</>}
        </button>
      </>
    }>
      <div className="trilha">
        {fila?.itens.length ? fila.itens.map((i) => {
          const ehOUltimo = ultimoDaEtapa.get(i.etapa_id) === i.id;
          return (
          <div key={i.id} className={`bloco trabalho-${i.trabalho} item-${i.estado}${escolhido === i.id ? " escolhido" : ""}`}
               title={`${i.perfil} · ${i.canal}. Clique para ver a situação.`} role="button" tabIndex={0} aria-pressed={escolhido === i.id}
               onClick={(e) => { if (!(e.target as HTMLElement).closest("button")) setEscolhido(escolhido === i.id ? null : i.id); }}
               onKeyDown={(e) => { if ((e.key === "Enter" || e.key === " ") && e.target === e.currentTarget) { e.preventDefault(); setEscolhido(escolhido === i.id ? null : i.id); } }}>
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
              <SeloDeEstado estado={estadoDoBloco(i, ehOUltimo)} />
              <span className="acoes-bloco">
                <button className="botao icone mini" title="Ver o log" onClick={() => setLog(i)}><FileText size={13} /></button>
                {i.estado === "rodando" && (
                  <button className="botao icone mini" title="Acompanhar ao vivo: abre um terminal com o que a IA está fazendo"
                          onClick={() => acompanhar(i)}><SquareTerminal size={13} /></button>
                )}
                {i.estado === "na_fila" && (
                  <button className="botao icone mini" title="Tirar da fila" onClick={() => api.DELETE("/api/fila/{item_id}", { params: { path: { item_id: i.id } } })}>
                    <Trash2 size={13} />
                  </button>
                )}
                {(i.estado === "falhou" || i.estado === "concluido") && (
                  <button className="botao icone mini" title="Tirar da linha do tempo (a etapa fica como está; o log continua na pasta do vídeo)"
                          onClick={() => tirarDaLinha(i)}><X size={13} /></button>
                )}
                {i.estado === "falhou" && ehOUltimo && (
                  <button className="botao mini-texto" title="Põe a etapa na fila de novo" onClick={() => tentarDeNovo(i)}>
                    <RotateCcw size={12} /> Tentar de novo
                  </button>
                )}
              </span>
            </span>
            {erroDoBloco[i.id] && <span className="erro-texto texto-cortado" title={erroDoBloco[i.id]}>{erroDoBloco[i.id]}</span>}
          </div>
          );
        }) : <div className="vazio"><span>{recorte && !todos ? `Nada na fila ${recorte.nome}. "Ver todos" mostra a fila inteira.`
          : "Nada na fila. Cada etapa que rodar aparece aqui como um bloco, em ordem."}</span></div>}
      </div>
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
