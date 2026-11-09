import { GitCompareArrows, Sparkles } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api, doisDigitos, formatarNumero as numero, mensagemDeErro, type Video } from "../api/cliente";
import type { components } from "../api/schema";
import { useAoVivo } from "../aoVivo";

type DadosDasVersoes = components["schemas"]["VersoesDeGancho"];

/** Tarefa 24: as 3 versões de gancho (depois do vídeo final aprovado) e o placar que compara as versões. */
export function VersoesDeGancho({ video }: { video: Video }) {
  const [dados, setDados] = useState<DadosDasVersoes | null>(null);
  const [confirmar, setConfirmar] = useState(false);
  const [aviso, setAviso] = useState("");
  const [erro, setErro] = useState("");
  const [criando, setCriando] = useState(false);
  const carregar = useCallback(async () => {
    const { data } = await api.GET("/api/videos/{video_id}/versoes-de-gancho", { params: { path: { video_id: video.id } } });
    setDados(data ?? null);
  }, [video.id]);
  useEffect(() => { setErro(""); carregar(); }, [carregar]);
  // só as etapas destas versões (e as do próprio vídeo, que libera o botão quando é aprovado)
  useAoVivo(["etapa"], (e) => {
    if (e.dados.alvo_tipo === "video" && (e.dados.alvo_id === video.id || dados?.versoes.some((v) => v.id === e.dados.alvo_id))) carregar();
  });

  const criar = async () => {
    setCriando(true); setErro(""); setConfirmar(false);
    const { data, error } = await api.POST("/api/videos/{video_id}/versoes-de-gancho", { params: { path: { video_id: video.id } } });
    setCriando(false);
    if (error) setErro(mensagemDeErro(error)); else setAviso(data?.mensagem ?? "");
    setTimeout(carregar, 1500);  // as versões são criadas em segundo plano
  };

  if (!dados) return null;
  const comparar = dados.versoes.length > 1;
  if (!comparar && !dados.pode_criar) return null;  // ainda não aprovado: o botão aparece depois do vídeo final aprovado
  return (
    <section className="versoes-de-gancho">
      <h4><GitCompareArrows size={13} /> Versões de gancho</h4>
      {dados.pode_criar && (
        <div className="linha">
          <p className="dica">Três versões irmãs, cada uma com um começo diferente (a pergunta do título, o número que surpreende,
            o meio da ação). Só o começo é narrado e montado de novo, e cada versão passa pela sua aprovação.</p>
          {!confirmar ? (
            <button type="button" className="botao" disabled={criando} onClick={() => setConfirmar(true)}><Sparkles size={14} /> Fazer 3 versões de gancho</button>
          ) : (
            <span className="linha">
              <span className="dica">Isso põe na fila, 3 vezes: um pedido ao Claude, a narração do começo e a montagem. Confirma?</span>
              <button type="button" className="botao" onClick={() => setConfirmar(false)}>Agora não</button>
              <button type="button" className="botao principal" disabled={criando} onClick={criar}>Sim, fazer as 3</button>
            </span>
          )}
        </div>
      )}
      {aviso && <p className="dica">{aviso}</p>}
      {erro && <p className="erro-texto">{erro}</p>}
      {comparar && (
        <table className="tabela">
          <thead><tr><th>Versão</th><th>Vídeo</th><th>Situação</th><th className="numeros">Views</th><th className="numeros">Curtidas</th>
            <th className="numeros">Comentários</th><th className="numeros">Retenção</th><th className="numeros">Cliques</th><th>Decisão</th></tr></thead>
          <tbody>
            {dados.versoes.map((v) => (
              <tr key={v.id}>
                <td>{v.gancho === "original" ? "original" : `gancho ${v.gancho}`}</td>
                <td title={v.titulo}>{doisDigitos(v.numero)}</td>
                <td className="dica">{v.etapa_atual ? `${v.etapa_atual} (${(v.estado_atual ?? "").replace("_", " ")})` : "pronto"}</td>
                <td className="numeros">{numero(v.visualizacoes)}</td>
                <td className="numeros">{numero(v.curtidas)}</td>
                <td className="numeros">{numero(v.comentarios)}</td>
                <td className="numeros">{v.retencao != null ? `${v.retencao}%` : "–"}</td>
                <td className="numeros">{v.ctr != null ? `${v.ctr}%` : "–"}</td>
                <td>{v.decisao === "validou" ? "validou" : v.decisao === "nao_validou" ? "não validou" : "–"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
