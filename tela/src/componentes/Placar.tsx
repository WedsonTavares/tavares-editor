import { KeyRound, RefreshCw, Trophy } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api, doisDigitos, formatarNumero as numero, mensagemDeErro, type Canal, type Placar } from "../api/cliente";
import { ChaveDoYouTube } from "./ChaveDoYouTube";
import { duracao } from "./Metricas";

const porcento = (n: number | null | undefined) => (n == null ? "–" : `${n.toLocaleString("pt-BR")}%`);
const DECISAO: Record<NonNullable<Placar["videos"][number]["decisao"]>, string> = { validou: "Validou", nao_validou: "Não validou" };

/** O placar do canal: os números de cada vídeo testado, lidos do YouTube de uma vez, e a regra da Fábrica. */
export function PlacarDoCanal({ canal }: { canal: Canal }) {
  const [placar, setPlacar] = useState<Placar | null>(null);
  const [link, setLink] = useState("");
  const [achado, setAchado] = useState("");
  const [lendo, setLendo] = useState(false);
  const [chave, setChave] = useState(false);
  const [erro, setErro] = useState("");

  const carregar = useCallback(async () => {
    const { data } = await api.GET("/api/canais/{canal_id}/placar", { params: { path: { canal_id: canal.id } } });
    if (data) { setPlacar(data); setLink((l) => l || data.canal_youtube || ""); }
  }, [canal.id]);
  useEffect(() => { carregar(); }, [carregar]);

  const caminho = { params: { path: { canal_id: canal.id } } };
  const guardarCanal = async () => {
    const { data, error } = await api.PUT("/api/canais/{canal_id}/youtube", { ...caminho, body: { link } });
    setErro(error ? mensagemDeErro(error) : "");
    if (data) setAchado(`Canal achado no YouTube: ${data.titulo}`);
    carregar();
  };
  const atualizar = async () => {
    setLendo(true);
    const { data, error } = await api.POST("/api/canais/{canal_id}/metricas/ler", caminho);
    setLendo(false);
    setErro(error ? mensagemDeErro(error) : "");
    if (data) setAchado([`${data.lidos} vídeo(s) atualizados, gastando ${data.unidades} unidade(s) da cota.`,
                         data.ligados_agora.length ? `Liguei pelo título publicado: ${data.ligados_agora.join(", ")}. Confira o link na aba Métricas de cada um.` : "",
                         data.sem_ligacao.length ? `Sem como ligar (título repetido ou não achado no canal): ${data.sem_ligacao.join(", ")}. Cole o link na aba Métricas.` : ""]
                        .filter(Boolean).join(" "));
    carregar();
  };

  if (!placar) return null;
  const [minimo, maximo] = placar.meta;
  return (
    <section className="placar">
      <h4><Trophy size={15} /> Placar do canal · {placar.testados} de {minimo} a {maximo} vídeos testados</h4>
      {!placar.tem_chave ? (
        <p className="aviso-linha">
          Para ler os números do YouTube, o perfil precisa da chave (grátis).
          <button className="botao" onClick={() => setChave(true)}><KeyRound size={14} /> Cadastrar a chave</button>
        </p>
      ) : (
        <div className="linha"><button className="botao mini-texto" onClick={() => setChave(true)}><KeyRound size={13} /> Chave e cota do YouTube</button></div>
      )}
      <div className="linha">
        <input className="entrada" value={link} onChange={(e) => setLink(e.target.value)} placeholder="Canal no YouTube (ex.: youtube.com/@romaemmapas)" />
        <button className="botao" onClick={guardarCanal} disabled={!link.trim() || !placar.tem_chave || link === placar.canal_youtube}>Guardar o canal</button>
        <button className="botao principal" onClick={atualizar} disabled={!placar.canal_youtube || !placar.tem_chave || lendo}>
          <RefreshCw size={14} /> {lendo ? "Lendo…" : "Atualizar números"}
        </button>
      </div>
      {achado && <p className="dica">{achado}</p>}
      {erro && <p className="erro-texto">{erro}</p>}
      {/* tarefa 41: o @ guardado aqui vira a marca d'água dos vídeos */}
      <p className="dica">
        Marca d'água dos vídeos: {placar.canal_youtube?.match(/@[\w.-]+/)?.[0] ?? "o nome do canal, até você guardar o link acima"}.
        Ela entra pequena e meio transparente no alto à esquerda, a partir do próximo quadro-chave ou montagem.
      </p>
      {placar.videos.length > 0 && (
        <div className="tabela-rolagem"><table className="tabela">
          <thead><tr><th>Vídeo</th><th title="Da primeira fala do roteiro">Abre com</th><th title="Da última fala do roteiro">Termina com</th>
            <th>Views</th><th title="O que o Claude gastou no vídeo, pela tabela da API (desde 12/11)">Custo IA</th><th title="O tempo das etapas do vídeo, somado (dos logs)">Tempo</th><th title="Do Studio">Engajadas</th><th title="Do Studio: de quem viu no feed, a parte que ficou em vez de passar">Visto x desl.</th>
            <th>Retenção</th><th>Curtidas</th><th>Comentários</th><th>Cliques</th><th>Decisão</th></tr></thead>
          <tbody>
            {placar.videos.map((v) => (
              <tr key={v.id}>
                <td className="texto-cortado titulo-tabela" title={v.lido_em ? `Lido em ${new Date(v.lido_em).toLocaleString("pt-BR")}` : "Ainda sem números"}>
                  <span className="numeros">{doisDigitos(v.numero)}</span> {v.titulo}
                </td>
                <td>{v.abertura ?? "–"}</td><td>{v.fim ?? "–"}</td>
                <td className="numeros">{numero(v.visualizacoes)}</td>
                <td className="numeros">{v.custo_ia == null ? "–" : `US$ ${v.custo_ia.toFixed(2).replace(".", ",")}`}</td>
                <td className="numeros">{v.tempo_s == null ? "–" : duracao(v.tempo_s)}</td>
                <td className="numeros">{numero(v.engajadas)}</td>
                <td className="numeros">{porcento(v.visto)}</td><td className="numeros">{porcento(v.retencao)}</td>
                <td className="numeros">{numero(v.curtidas)}</td><td className="numeros">{numero(v.comentarios)}</td>
                <td className="numeros">{porcento(v.ctr)}</td><td>{v.decisao ? DECISAO[v.decisao] : "–"}</td>
              </tr>
            ))}
          </tbody>
        </table></div>
      )}
      {placar.fora_do_painel.length > 0 && (
        <p className="dica">No YouTube, mas não no painel: {placar.fora_do_painel.map((f) => f.titulo).join("; ")}. Se algum for de um vídeo do painel, cole o link na aba Métricas dele.</p>
      )}
      <p className="dica">{placar.regra}</p>
      {placar.monetizacao && <p className="dica">{placar.monetizacao}</p>}
      {chave && <ChaveDoYouTube perfilId={placar.perfil_id} aoFechar={() => { setChave(false); carregar(); }} />}
    </section>
  );
}
