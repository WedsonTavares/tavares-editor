import { CircleCheck, CircleX, ExternalLink, History, RefreshCw, Search, Trophy } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api, formatarNumero as numero, mensagemDeErro, type Canal, type Candidato, type Nicho, type NichoDaPesquisa, type Perfil, type Video,
         type Pesquisa, type SugestaoDeCanal } from "../api/cliente";
import { useAoVivo } from "../aoVivo";
import { Janela } from "./Basicos";
import { VideosDeSucesso } from "./VideosDeSucesso";

const dataCurta = (iso?: string | null) => (iso ? new Date(iso).toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit" }) : "data não conferida");

/** Um canal achado: os números, os vídeos que estouraram e o que o Claude achou dele pelas regras da Fábrica. */
function CartaoDoCandidato({ c, aoEscolher }: { c: Candidato; aoEscolher?: (c: Candidato) => void }) {
  const f = c.filtro;
  return (
    <li className={f?.aprovado === false ? "candidato reprovado" : "candidato"}>
      <div className="candidato-topo">
        <a href={c.link} target="_blank" rel="noreferrer"><strong>{c.nome}</strong> <ExternalLink size={12} /></a>
        <span className="dica">criado em {dataCurta(c.criado_em)}{c.dias != null ? ` (${c.dias} ${c.dias === 1 ? "dia" : "dias"})` : ""} · {numero(c.inscritos)} inscritos · {c.formato === "vertical" ? "Shorts" : "vídeos longos"}</span>
        {c.views_por_dia != null
          ? <span className={c.calor === "quente" ? "selo-sucessos quente numeros" : "selo-sucessos numeros"}>{numero(c.views_por_dia)} views por dia</span>
          : <span className="selo-sucessos numeros">{c.sucessos} com 100 mil+</span>}
      </div>
      <ul className="tops">
        {c.top.slice(0, 3).map((t) => (
          <li key={t.link}><a href={t.link} target="_blank" rel="noreferrer">{t.titulo}</a> <span className="numeros">{numero(t.views)} views</span></li>
        ))}
      </ul>
      {f ? (
        <p className={f.aprovado ? "veredito ok" : "veredito"}>
          {f.aprovado ? <CircleCheck size={14} /> : <CircleX size={14} />} {f.motivo}
          {f.aprovado && f.nome_brasileiro && <> Sugestão: <strong>{f.nome_brasileiro}</strong> ({f.nicho_sugerido}). {f.angulo}</>}
        </p>
      ) : <p className="dica">Sem o julgamento do Claude (veja os avisos).</p>}
      {aoEscolher && (
        <div className="linha"><button className="botao" onClick={() => aoEscolher(c)}>
          {f?.aprovado === false ? "Escolher mesmo assim" : "Escolher este como canal modelo"}</button></div>
      )}
    </li>
  );
}

/** Tarefa 42: um nicho que o Claude montou com os canais aprovados, com o calor, os temas que estão dando certo e os canais. */
function CartaoDoNicho({ n, canais, aoVerVideos }: { n: NichoDaPesquisa; canais: Map<string, Candidato>; aoVerVideos: () => void }) {
  return (
    <li className={n.calor === "quente" ? "nicho-achado quente" : "nicho-achado"}>
      <div className="candidato-topo">
        <strong>{n.nome}</strong>
        <span className={n.calor === "quente" ? "selo-sucessos quente" : "selo-sucessos"}>{n.calor === "quente" ? "Quente" : "Aquecido"}</span>
        <span className="dica numeros">{n.novos} {n.novos === 1 ? "canal novo" : "canais novos"} · {numero(n.views_por_dia)} views por dia somadas</span>
      </div>
      {(n.temas ?? []).length > 0 && (
        <div className="temas-do-nicho" aria-label="Temas que estão dando certo">
          {(n.temas ?? []).map((t) => <span key={t} className="etiqueta">{t}</span>)}
        </div>
      )}
      {n.por_que && <p className="dica">{n.por_que}</p>}
      {n.angulo && <p className="dica">Para o Brasil: {n.angulo}</p>}
      <p className="dica">Canais: {n.canais.map((id, i) => {
        const c = canais.get(id);
        return <span key={id}>{i ? ", " : ""}{c ? <a href={c.link} target="_blank" rel="noreferrer">{c.nome}</a> : id}</span>;
      })}</p>
      {/* tarefa 120: os vídeos de verdade do nicho, para escolher qual fazer */}
      <div className="linha"><button className="botao" onClick={aoVerVideos}><Trophy size={14} /> Ver os vídeos de sucesso</button></div>
    </li>
  );
}

/** A pesquisa dos nichos quentes e aquecidos: o andamento ao vivo e, no fim, os nichos com os temas e os canais (os
 *  quentes podem virar canal modelo; os aquecidos ficam para acompanhar). */
export function PesquisaDeNichos({ pesquisaId, nichos, aoFechar, aoEscolhido, aoPesquisarDeNovo, aoCriado }: {
  pesquisaId: number; nichos: Nicho[]; aoFechar: () => void;
  aoEscolhido: (nicho: Nicho, sugestao: SugestaoDeCanal) => void; aoPesquisarDeNovo: (p: Pesquisa) => void;
  aoCriado: (canal: Canal, video: Video) => void;  // tarefa 120: o vídeo que nasceu de um vídeo de sucesso
}) {
  const [p, setP] = useState<Pesquisa | null>(null);
  const [escolhendo, setEscolhendo] = useState<Candidato | null>(null);
  const [videosDe, setVideosDe] = useState<number | null>(null);  // tarefa 120: o nicho cujos vídeos de sucesso estão abertos
  const [nomeDoNicho, setNomeDoNicho] = useState("");
  const [nichoId, setNichoId] = useState<number | "novo">("novo");
  const [erro, setErro] = useState("");

  const ver = useCallback(async () => {
    const { data } = await api.GET("/api/pesquisas/{pesquisa_id}", { params: { path: { pesquisa_id: pesquisaId } } });
    if (data) setP(data);
  }, [pesquisaId]);
  useEffect(() => { ver(); }, [ver]);
  useAoVivo(["pesquisa"], (e) => { if (e.dados.id === pesquisaId) ver(); });

  const escolher = (c: Candidato) => { setEscolhendo(c); setNomeDoNicho(c.filtro?.nicho_sugerido ?? ""); setNichoId(p?.nicho_id ?? "novo"); };
  const confirmar = async () => {
    if (!escolhendo) return;
    const body = nichoId === "novo" ? { canal_id: escolhendo.canal_id, nome_do_nicho: nomeDoNicho } : { canal_id: escolhendo.canal_id, nicho_id: nichoId };
    const { data, error } = await api.POST("/api/pesquisas/{pesquisa_id}/escolher", { params: { path: { pesquisa_id: pesquisaId } }, body });
    if (error || !data) { setErro(mensagemDeErro(error)); return; }
    aoEscolhido(data.nicho, data.canal);
  };

  const titulo = p?.tema ? `Pesquisa de nichos: ${p.tema}` : "Pesquisa geral de nichos";
  const candidatos = p?.candidatos ?? [], promissores = p?.promissores ?? [];
  const nichosAchados = p?.nichos ?? [];
  const porId = new Map([...candidatos, ...promissores].map((c) => [c.canal_id, c] as const));
  const novaRegra = [...candidatos, ...promissores].some((c) => c.calor != null);  // as pesquisas antigas não têm calor
  return (
    <Janela titulo={titulo} aoFechar={aoFechar} larga>
      {!p || p.estado === "rodando" ? (
        <div className="vazio">
          <Search size={28} />
          <strong>Pesquisando…</strong>
          <span>{p?.andamento ?? "Começando…"}</span>
          <span className="dica">Pode fechar esta janela: a pesquisa continua e fica guardada em "Pesquisas de nichos".</span>
        </div>
      ) : p.estado === "falhou" ? (
        <p className="erro-texto">{p.mensagem}</p>
      ) : escolhendo ? null : videosDe !== null && nichosAchados[videosDe] ? (
        <VideosDeSucesso pesquisaId={pesquisaId} indice={videosDe} nome={nichosAchados[videosDe].nome}
                         canais={nichos.flatMap((n) => n.canais ?? [])} aoVoltar={() => setVideosDe(null)} aoCriado={aoCriado} />
      ) : (
        <>
          <p className="dica">
            {novaRegra
              ? <>Canais gringos criados nos últimos {p.janela_dias} dias. Quente: 10 mil views por dia desde a criação, ou um vídeo
                  com 100 mil. Aquecido: 2 mil por dia, ou um vídeo com 20 mil. </>
              : <>Canais gringos criados nos últimos {p.janela_dias} dias com 3 ou mais vídeos de 100 mil views. </>}
            Conferidos em {new Date(p.criada_em).toLocaleString("pt-BR")}.
            {p.desatualizada && " Esta pesquisa tem mais de 7 dias: o que viraliza muda rápido."}
          </p>
          {p.desatualizada && <div className="linha"><button className="botao" onClick={() => aoPesquisarDeNovo(p)}><RefreshCw size={14} /> Pesquisar de novo</button></div>}
          {(p.avisos ?? []).map((a) => <p key={a} className="aviso-linha">{a}</p>)}
          {nichosAchados.length > 0 && (
            <section aria-label="Nichos">
              <h4>Nichos ({nichosAchados.length})</h4>
              <ul className="candidatos">{nichosAchados.map((n, i) => <CartaoDoNicho key={n.nome} n={n} canais={porId} aoVerVideos={() => setVideosDe(i)} />)}</ul>
            </section>
          )}
          {candidatos.length === 0 && <p>Nenhum canal quente desta vez. {promissores.length ? "Veja os aquecidos abaixo, ou pesquise de novo em alguns dias." : "Tente um nicho ou pesquise de novo em alguns dias."}</p>}
          {candidatos.length > 0 && <h4>{novaRegra ? `Canais quentes (${candidatos.length})` : `Candidatos (${candidatos.length})`}</h4>}
          <ul className="candidatos">{candidatos.map((c) => <CartaoDoCandidato key={c.canal_id} c={c} aoEscolher={escolher} />)}</ul>
          {promissores.length > 0 && (
            <details>
              <summary>{novaRegra ? `Canais aquecidos: ${promissores.length} crescendo, ainda não quentes (acompanhar)`
                                  : `Promissores: ${promissores.length} canais novos com 1 ou 2 vídeos estourados (acompanhar)`}</summary>
              <p className="dica">Um sucesso isolado pode ser sorte (regra da Fábrica): estes ficam para acompanhar, não para escolher.</p>
              <ul className="candidatos">{promissores.map((c) => <CartaoDoCandidato key={c.canal_id} c={c} />)}</ul>
            </details>
          )}
          <p className="dica">Ficaram de fora: {Object.entries(p.descartados ?? {}).map(([motivo, n]) => `${n} ${motivo}`).join("; ")}.</p>
        </>
      )}
      {escolhendo && (
        <div className="escolha">
          <strong>{escolhendo.nome} como canal modelo</strong>
          <label className="campo">
            <span>Em qual nicho?</span>
            <select className="entrada" value={nichoId} onChange={(e) => setNichoId(e.target.value === "novo" ? "novo" : Number(e.target.value))}>
              <option value="novo">Um nicho novo</option>
              {nichos.map((n) => <option key={n.id} value={n.id}>{n.nome}</option>)}
            </select>
          </label>
          {nichoId === "novo" && (
            <label className="campo">
              <span>Nome do nicho novo</span>
              <input className="entrada" value={nomeDoNicho} onChange={(e) => setNomeDoNicho(e.target.value)} maxLength={80} placeholder="Ex.: História em mapas" />
            </label>
          )}
          <p className="dica">Depois você escolhe o estilo e a voz do canal, com o canal modelo já preenchido.</p>
          {erro && <p className="erro-texto">{erro}</p>}
          <div className="acoes">
            <button className="botao" onClick={() => setEscolhendo(null)}>Voltar</button>
            <button className="botao principal" disabled={nichoId === "novo" && !nomeDoNicho.trim()} onClick={confirmar}>Continuar</button>
          </div>
        </div>
      )}
      {!escolhendo && <div className="acoes"><button className="botao" onClick={aoFechar}>Fechar</button></div>}
    </Janela>
  );
}

/** As pesquisas guardadas do perfil: abrir de novo, ver se venceu (7 dias) e pesquisar de novo. */
export function ListaDePesquisas({ perfil, aoAbrir, aoFechar }: { perfil: Perfil; aoAbrir: (id: number) => void; aoFechar: () => void }) {
  const [lista, setLista] = useState<Pesquisa[] | null>(null);
  useEffect(() => {
    api.GET("/api/perfis/{perfil_id}/pesquisas", { params: { path: { perfil_id: perfil.id } } }).then(({ data }) => setLista(data ?? []));
  }, [perfil.id]);
  return (
    <Janela titulo="Pesquisas de nichos" aoFechar={aoFechar}>
      {lista?.length === 0 && <p className="dica">Nenhuma pesquisa ainda. Ela começa em Novo nicho → Criar um nicho novo → Pesquise para mim.</p>}
      <ul className="contas">
        {lista?.map((p) => (
          <li key={p.id} className="conta">
            <History size={14} />
            <span className="conta-nome">
              <strong>{p.tema || "Pesquisa geral"}</strong>
              <small>{new Date(p.criada_em).toLocaleString("pt-BR")} · {p.estado === "rodando" ? "rodando"
                : `${(p.nichos ?? []).length ? `${(p.nichos ?? []).length} nichos · ` : ""}${(p.candidatos ?? []).length} quentes · ${(p.promissores ?? []).length} aquecidos`}{p.desatualizada ? " · vencida" : ""}</small>
            </span>
            <button className="botao" onClick={() => aoAbrir(p.id)}>Abrir</button>
          </li>
        ))}
      </ul>
      <div className="acoes"><button className="botao" onClick={aoFechar}>Fechar</button></div>
    </Janela>
  );
}
