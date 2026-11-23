import { Check, KeyRound, RefreshCw, ThumbsDown, ThumbsUp, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api, formatarNumero as numero, mensagemDeErro, type Etapa, type MetricasDoVideo, type Video } from "../api/cliente";
import { useAoVivo } from "../aoVivo";
import { ChaveDoYouTube } from "./ChaveDoYouTube";
import { VersoesDeGancho } from "./Ganchos";

// 12/11: o custo da IA do vídeo (pedido do Wedson: "precificar cada vídeo x retorno")
const dolar = (n: number) => `US$ ${n.toFixed(2).replace(".", ",")}`;
const tokens = (n: number) => (n >= 1e6 ? `${(n / 1e6).toFixed(2).replace(".", ",")} mi` : n >= 1e3 ? `${Math.round(n / 1e3)} mil` : String(n));
const minutos = (s: number) => `${(s / 60).toFixed(1).replace(".", ",")} min`;
/** 13/11: o tempo de criação em palavras (45 s, 29 min, 1 h 05 min). */
export const duracao = (s: number) => (s < 60 ? `${Math.round(s)} s` : s < 3600 ? `${Math.floor(s / 60)} min`
  : `${Math.floor(s / 3600)} h ${String(Math.floor((s % 3600) / 60)).padStart(2, "0")} min`);
const NOME_DA_ETAPA: Record<string, string> = { roteiro: "Roteiro", "quadro-chave": "Quadro-chave", decupagem: "Decupagem",
  ajustes: "Ajustes", pacote: "Pacote", metricas: "Métricas", conversa: "Conversa", outra: "Outra", narracao: "Narração",
  montagem: "Montagem", "busca do dia": "Busca do dia" };

const quando = (iso: string) => new Date(iso).toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });

/** Etapa 12: os números do vídeo publicado, os dois do Studio, a sua decisão e a proposta para a skill do canal. */
export function MetricasDoVideoPublicado({ video }: { video: Video }) {
  const [m, setM] = useState<MetricasDoVideo | null>(null);
  const [etapa12, setEtapa12] = useState<Etapa | null>(null);
  const [link, setLink] = useState("");
  const [visto, setVisto] = useState("");
  const [engajadas, setEngajadas] = useState("");
  const [retencao, setRetencao] = useState("");
  const [ctr, setCtr] = useState("");
  const [porque, setPorque] = useState("");
  const [pedido, setPedido] = useState("");
  const [lendo, setLendo] = useState(false);
  const [chave, setChave] = useState(false);
  const [erro, setErro] = useState("");

  const carregar = useCallback(async () => {
    const [{ data }, { data: etapas }] = await Promise.all([
      api.GET("/api/videos/{video_id}/metricas", { params: { path: { video_id: video.id } } }),
      api.GET("/api/videos/{video_id}/etapas", { params: { path: { video_id: video.id } } }),
    ]);
    if (data) {
      setM(data);
      setLink((l) => l || data.link || "");
      setVisto((v) => v || (data.visto?.toString() ?? ""));
      setEngajadas((v) => v || (data.engajadas?.toString() ?? ""));
      setRetencao((r) => r || (data.retencao?.toString() ?? ""));
      setCtr((c) => c || (data.ctr?.toString() ?? ""));
    }
    setEtapa12(etapas?.find((e) => e.numero === 12) ?? null);
  }, [video.id]);
  useEffect(() => { carregar(); }, [carregar]);
  useAoVivo(["etapa"], (e) => { if (e.dados.alvo_tipo === "video" && e.dados.alvo_id === video.id) carregar(); });

  const resultado = (error: unknown) => { setErro(error ? mensagemDeErro(error) : ""); carregar(); };
  const caminho = { params: { path: { video_id: video.id } } };
  const guardarLink = async () => resultado((await api.PUT("/api/videos/{video_id}/publicacao", { ...caminho, body: { link } })).error);
  const ler = async () => {
    setLendo(true);
    const { error } = await api.POST("/api/videos/{video_id}/metricas/ler", caminho);
    setLendo(false);
    resultado(error);
  };
  const guardarStudio = async () => {
    const num = (v: string) => (v.trim() ? Number(v.replace(",", ".")) : null);
    const inteiro = (v: string) => (v.trim() ? Number(v.replace(/\D/g, "")) : null);
    const body = { visto: num(visto), engajadas: inteiro(engajadas), retencao: num(retencao), ctr: num(ctr) };
    resultado((await api.PUT("/api/videos/{video_id}/publicacao", { ...caminho, body })).error);
  };
  const decidir = async (validou: boolean) =>
    resultado((await api.POST("/api/videos/{video_id}/decisao", { ...caminho, body: { validou, porque } })).error);

  if (!m) return <div className="area-corpo"><p className="dica">Carregando as métricas…</p></div>;
  const proposta = etapa12?.estado === "esperando_aprovacao" ? m.proposta : null;
  const podeDecidir = m.pode_decidir;

  return (
    <div className="area-corpo metricas">
      {!m.tem_chave ? (
        <p className="aviso-linha">
          Para ler os números, o perfil precisa da chave do YouTube (grátis).
          <button className="botao" onClick={() => setChave(true)}><KeyRound size={14} /> Cadastrar a chave</button>
        </p>
      ) : (
        <div className="linha"><button className="botao mini-texto" onClick={() => setChave(true)}><KeyRound size={13} /> Chave e cota do YouTube</button></div>
      )}

      <section>
        <h4>Publicado no YouTube</h4>
        <div className="linha">
          <input className="entrada" value={link} onChange={(e) => setLink(e.target.value)} placeholder="Link do vídeo (youtube.com/shorts/...)" />
          <button className="botao" onClick={guardarLink} disabled={!link.trim() || link === m.link}>Guardar o link</button>
          <button className="botao principal" onClick={ler} disabled={!m.youtube_id || !m.tem_chave || lendo}>
            <RefreshCw size={14} /> {lendo ? "Lendo…" : "Ler os números agora"}
          </button>
        </div>
        <p className="dica">Dica: no placar do canal, "Atualizar números" lê todos os vídeos do canal de uma vez e liga cada um pelo título publicado.</p>
        {video.jeito !== "material" && (
          <p className="dica">Quando o YouTube confirmar o link que você guardou, os arquivos deste vídeo (inclusive o vídeo final) vão para a
            Lixeira, e ficam só os textos que as métricas leem.</p>
        )}
        {m.leituras.length > 0 ? (
          <table className="tabela">
            <thead><tr><th>Lido em</th><th>Views</th><th>Curtidas</th><th>Comentários</th><th>Do Studio</th></tr></thead>
            <tbody>
              {[...m.leituras].reverse().map((l, i) => (
                <tr key={i}>
                  <td>{quando(l.data)}</td><td className="numeros">{numero(l.visualizacoes)}</td>
                  <td className="numeros">{numero(l.curtidas)}</td><td className="numeros">{numero(l.comentarios)}</td>
                  <td className="dica">{[l.horas_de_exibicao != null && `${l.horas_de_exibicao.toLocaleString("pt-BR")} h de exibição`,
                                          l.inscritos_ganhos != null && `+${l.inscritos_ganhos} inscritos`].filter(Boolean).join(" · ")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : <p className="dica">Nenhuma leitura ainda.</p>}
      </section>

      <section>
        <h4>Do YouTube Studio</h4>
        <p className="dica">Esses números só aparecem para o dono do canal, no Studio: copie de lá. Num Short, o que decide é o visto x deslizado
          (de quem viu o vídeo no feed, a parte que ficou em vez de passar; em inglês, viewed vs. swiped away) e as views engajadas,
          que são as que valem para comparar e para monetizar.</p>
        <div className="linha">
          <label>Visto x deslizado (%) <input className="entrada curta" inputMode="decimal" value={visto} onChange={(e) => setVisto(e.target.value)} /></label>
          <label>Views engajadas <input className="entrada curta" inputMode="numeric" value={engajadas} onChange={(e) => setEngajadas(e.target.value)} /></label>
          <label>Retenção média (%) <input className="entrada curta" inputMode="decimal" value={retencao} onChange={(e) => setRetencao(e.target.value)} /></label>
          <label>Taxa de cliques (%) <input className="entrada curta" inputMode="decimal" value={ctr} onChange={(e) => setCtr(e.target.value)} /></label>
          <button className="botao" onClick={guardarStudio}>Guardar</button>
        </div>
        {m.do_studio.length > 1 && (
          <p className="dica">Antes: {m.do_studio.slice(0, -1).reverse().map((s) => `${quando(s.data)}: visto ${s.visto ?? "–"}%, engajadas ${numero(s.engajadas)}, retenção ${s.retencao ?? "–"}%, cliques ${s.ctr ?? "–"}%`).join(" · ")}</p>
        )}
      </section>

      <section>
        <h4>Custo da IA neste vídeo</h4>
        {m.uso_da_ia ? (
          <>
            <p>{dolar(m.uso_da_ia.custo_usd)} equivalente · {tokens(m.uso_da_ia.tokens)} de tokens · {minutos(m.uso_da_ia.duracao_s)} de Claude</p>
            <table className="tabela">
              <thead><tr><th>Etapa</th><th>Chamadas</th><th>Tokens</th><th>Custo</th><th>Tempo</th></tr></thead>
              <tbody>
                {m.uso_da_ia.por_etapa.map((e) => (
                  <tr key={e.etapa}>
                    <td>{NOME_DA_ETAPA[e.etapa] ?? e.etapa}</td><td className="numeros">{e.chamadas}</td>
                    <td className="numeros">{tokens(e.tokens)}</td><td className="numeros">{dolar(e.custo_usd)}</td>
                    <td className="numeros">{minutos(e.duracao_s)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="dica">Na assinatura não se paga por token: o valor é o que custaria pela tabela da API, e serve para comparar os vídeos com o retorno.</p>
          </>
        ) : <p className="dica">Sem registro. O painel anota o uso do Claude desde 12/11; os vídeos feitos antes não têm.</p>}
      </section>

      <section>
        <h4>Tempo de criação</h4>
        {m.tempo_de_criacao ? (
          <>
            <p>{duracao(m.tempo_de_criacao.trabalho_s)} de trabalho das etapas · {duracao(m.tempo_de_criacao.do_comeco_ao_fim_s)} do começo ao fim, contando as suas aprovações</p>
            <table className="tabela">
              <thead><tr><th>Etapa</th><th>Rodadas</th><th>Tempo</th></tr></thead>
              <tbody>
                {m.tempo_de_criacao.por_etapa.map((e) => (
                  <tr key={e.etapa}>
                    <td>{NOME_DA_ETAPA[e.etapa] ?? e.etapa}</td><td className="numeros">{e.rodadas}</td>
                    <td className="numeros">{duracao(e.duracao_s)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </>
        ) : <p className="dica">Sem registro: o tempo sai dos logs das etapas, na pasta do vídeo.</p>}
      </section>

      <section>
        <h4>Decisão</h4>
        {m.decisao && <p>{m.decisao === "validou" ? "Validou" : "Não validou"}{m.porque ? `: ${m.porque}` : "."}</p>}
        {podeDecidir && (
          <>
            <textarea className="entrada" rows={2} value={porque} onChange={(e) => setPorque(e.target.value)}
                      placeholder="Por quê? (ex.: 2 mil views em 48 h, retenção acima de 70%)" />
            <div className="linha">
              <button className="botao principal" onClick={() => decidir(true)}><ThumbsUp size={14} /> Validou</button>
              <button className="botao" onClick={() => decidir(false)}><ThumbsDown size={14} /> Não validou</button>
            </div>
            <p className="dica">Validou: o Claude propõe o que este vídeo ensina para a skill do canal, e a proposta só entra com a sua aprovação. A regra da Fábrica é testar de 10 a 15 vídeos antes de escalar ou descartar o canal.</p>
          </>
        )}
        {etapa12 && ["na_fila", "rodando"].includes(etapa12.estado) && <p className="dica">O Claude está escrevendo a proposta para a skill do canal…</p>}
      </section>

      {proposta && etapa12 && (
        <section>
          <h4>Proposta para a skill do canal</h4>
          <pre className="log proposta">{proposta}</pre>
          <div className="linha">
            <button className="botao principal" onClick={async () => resultado((await api.POST("/api/etapas/{etapa_id}/aprovar", { params: { path: { etapa_id: etapa12.id } } })).error)}>
              <Check size={14} /> Aprovar a nova skill
            </button>
            <button className="botao" onClick={async () => resultado((await api.POST("/api/videos/{video_id}/proposta/descartar", caminho)).error)}>
              <X size={14} /> Não mudar a skill
            </button>
          </div>
          <div className="linha">
            <input className="entrada" value={pedido} onChange={(e) => setPedido(e.target.value)} placeholder="Ou peça outra proposta: o que mudar?" />
            <button className="botao" disabled={!pedido.trim()} onClick={async () => {
              const { error } = await api.POST("/api/etapas/{etapa_id}/reprovar", { params: { path: { etapa_id: etapa12.id } }, body: { comentario: pedido } });
              setPedido(""); resultado(error);
            }}>Pedir outra proposta</button>
          </div>
        </section>
      )}

      {erro && <p className="erro-texto">{erro}</p>}
      {chave && <ChaveDoYouTube perfilId={m.perfil_id} aoFechar={() => { setChave(false); carregar(); }} />}
      <VersoesDeGancho video={video} />
    </div>
  );
}
