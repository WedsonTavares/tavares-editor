import { CircleAlert, RotateCcw } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api, mensagemDeErro, urlDeMidia, type RevisaoDosQuadros, type Video } from "../api/cliente";
import { useAoVivo } from "../aoVivo";

/** Tarefa 122g/122i (pedido do Wedson em 21/11): todos os quadros que a revisão do desenho mediu, com a cena e o segundo,
 *  os que a conferência acusou marcados com o problema, e a correção só das cenas escolhidas. */
export function QuadrosDaRevisao({ video }: { video: Video }) {
  const [revisao, setRevisao] = useState<RevisaoDosQuadros | null>(null);
  const [escolhidas, setEscolhidas] = useState<string[]>([]);
  const [comentario, setComentario] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [aviso, setAviso] = useState("");
  const [erro, setErro] = useState("");
  const [versao, setVersao] = useState(0);  // o quadro refeito tem o mesmo nome: o endereço muda para o navegador buscar de novo

  const carregar = useCallback(async () => {
    const { data } = await api.GET("/api/videos/{video_id}/revisao", { params: { path: { video_id: video.id } } });
    setRevisao(data ?? null);
    setVersao((v) => v + 1);
  }, [video.id]);
  useEffect(() => { setEscolhidas([]); setComentario(""); setAviso(""); setErro(""); carregar(); }, [carregar]);
  useAoVivo(["etapa"], (e) => { if (e.dados.alvo_tipo === "video" && e.dados.alvo_id === video.id) carregar(); });

  if (!revisao || !revisao.quadros.length) return null;
  const marcados = revisao.quadros.filter((q) => q.marcado).length;
  // 23/11: o aviso de um instante que não cai em nenhum quadro não pinta quadro certo: fica só na lista
  const semQuadro = revisao.folhas ? [] : revisao.problemas.filter((p) => !revisao.quadros.some((q) => (q.problemas ?? []).includes(p.texto)));
  const alternar = (cena: string) =>
    setEscolhidas((atual) => (atual.includes(cena) ? atual.filter((c) => c !== cena) : [...atual, cena]));
  const corrigir = async () => {
    setEnviando(true); setErro(""); setAviso("");
    const { error } = await api.POST("/api/videos/{video_id}/quadro-chave/corrigir", {
      params: { path: { video_id: video.id } }, body: { cenas: escolhidas, comentario } });
    setEnviando(false);
    if (error) { setErro(mensagemDeErro(error)); return; }
    setAviso(`A correção de ${escolhidas.join(", ")} entrou na fila. Só essas cenas mudam; a fala e o resto do vídeo ficam como estão.`);
    setEscolhidas([]); setComentario("");
  };

  return (
    <section className="revisao-quadros">
      <header className="revisao-topo">
        <strong>{revisao.folhas ? "As folhas da revisão" : `Todos os quadros (${revisao.quadros.length})`}</strong>
        {!revisao.folhas && (marcados
          ? <span className="estado estado-esperando_aprovacao"><CircleAlert size={11} /> {marcados} com problema</span>
          : <span className="dica">{semQuadro.length ? "nenhum quadro com problema" : "nenhum problema medido"}</span>)}
      </header>
      {semQuadro.length > 0 && (
        <ul className="revisao-problemas">
          {semQuadro.map((p, i) => <li key={i}><strong>{p.cena}</strong>, {p.de.toLocaleString("pt-BR")} s (entre um quadro e outro): {p.texto}</li>)}
        </ul>
      )}
      {revisao.folhas && (
        <p className="dica">Este quadro-chave é de antes da lista de quadros: aqui estão as folhas que a revisão desenhou. Refaça o
          quadro-chave para ver cada quadro com a marca do problema.</p>
      )}
      {revisao.folhas && revisao.problemas.length > 0 && (
        <ul className="revisao-problemas">
          {revisao.problemas.map((p, i) => <li key={i}><strong>{p.cena}</strong>, {p.de.toLocaleString("pt-BR")} s: {p.texto}</li>)}
        </ul>
      )}
      <div className="quadros quadros-revisao">
        {revisao.quadros.map((q) => (
          <figure key={q.nome} className={q.marcado ? "marcado" : undefined}>
            <img src={urlDeMidia(`/api/videos/${video.id}/revisao/${q.nome}?v=${versao}`)} alt={q.cena ? `${q.cena}, ${q.segundo} s` : q.nome} loading="lazy" />
            <figcaption>
              {q.cena ? <>
                <span className="numeros">{q.cena} · {(q.segundo ?? 0).toLocaleString("pt-BR", { minimumFractionDigits: 1 })} s</span>
                <label className="escolher-cena">
                  <input type="checkbox" checked={escolhidas.includes(q.cena)} onChange={() => alternar(q.cena!)} /> corrigir
                </label>
              </> : q.nome}
              {(q.problemas ?? []).map((p, i) => <span key={i} className="erro-texto">{p}</span>)}
            </figcaption>
          </figure>
        ))}
      </div>
      {!revisao.folhas && (
        <div className="corrigir-cenas">
          <p className="dica">Marque "corrigir" nas cenas com erro. O Claude mexe só nelas e só no que está errado; a fala, as outras
            cenas e o resto do vídeo ficam como estão (o painel confere e desfaz o que mudar fora delas).</p>
          <textarea className="entrada area-texto" rows={2} value={comentario} onChange={(e) => setComentario(e.target.value)}
            placeholder="O que está errado (opcional: os problemas marcados já vão junto)" aria-label="O que está errado nas cenas" />
          <div className="acoes">
            <button className="botao principal" disabled={!escolhidas.length || enviando} onClick={corrigir}>
              <RotateCcw size={14} /> Corrigir {escolhidas.length ? `${escolhidas.length === 1 ? "a cena" : "as cenas"} ${escolhidas.join(", ")}` : "as cenas marcadas"}
            </button>
          </div>
          {aviso && <p className="dica">{aviso}</p>}
          {erro && <p className="erro-texto">{erro}</p>}
        </div>
      )}
    </section>
  );
}
