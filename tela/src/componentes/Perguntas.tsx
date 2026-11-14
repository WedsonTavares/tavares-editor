import { Check, SendHorizontal } from "lucide-react";
import { useEffect, useState } from "react";
import { api, mensagemDeErro, type Pergunta } from "../api/cliente";

/** Com "varias", cada clique liga ou desliga a opção; a resposta vai como "A; B". */
function alternarOpcao(atual: string, opcao: string) {
  const escolhidas = atual ? atual.split("; ") : [];
  return (escolhidas.includes(opcao) ? escolhidas.filter((x) => x !== opcao) : [...escolhidas, opcao]).join("; ");
}

type Etapa = { id: number; nome: string };

/** As perguntas do Claude no formato das rodadas: pergunta, opções e a recomendação já marcada. Ficam dentro da
 *  Conversa (tarefa 29, pedido do Wedson: "tudo via chat"). */
export function FormularioDePerguntas({ etapa, aoResponder }: { etapa: Etapa; aoResponder: () => void }) {
  const [perguntas, setPerguntas] = useState<Pergunta[]>([]);
  const [respostas, setRespostas] = useState<Record<string, string>>({});
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [podeManter, setPodeManter] = useState(false);  // tarefa 96: a etapa já tem o resultado pronto

  useEffect(() => {
    setPerguntas([]); setErro("");
    api.GET("/api/etapas/{etapa_id}/perguntas", { params: { path: { etapa_id: etapa.id } } }).then(({ data, error }) => {
      if (error || !data) { setErro(mensagemDeErro(error)); return; }
      setPerguntas(data.perguntas);
      setPodeManter(!!data.pode_manter);
      setRespostas(Object.fromEntries(data.perguntas.map((p) => [p.id, p.recomendacao])));
    });
  }, [etapa.id]);

  const enviar = async (aceitarTodas: boolean) => {
    setEnviando(true);
    const { error } = await api.POST("/api/etapas/{etapa_id}/responder", {
      params: { path: { etapa_id: etapa.id } },
      body: aceitarTodas ? { aceitar_recomendacoes: true } : { respostas },
    });
    setEnviando(false);
    if (error) setErro(mensagemDeErro(error));
    else aoResponder();
  };
  const manter = async () => {  // tarefa 96: sem responder, nada roda de novo e a etapa é aprovada
    setEnviando(true);
    const { error } = await api.POST("/api/etapas/{etapa_id}/manter", { params: { path: { etapa_id: etapa.id } } });
    setEnviando(false);
    if (error) setErro(mensagemDeErro(error));
    else aoResponder();
  };
  const responder = (id: string, valor: string) => setRespostas((r) => ({ ...r, [id]: valor }));

  return (
    <>
      <div className="perguntas">
        {perguntas.map((p) => (
          <fieldset key={p.id} className="pergunta">
            <legend><span className="numero">{p.id}</span> {p.titulo}</legend>
            <p>{p.texto}</p>
            {p.opcoes?.length ? (
              <div className="opcoes" role="radiogroup" aria-label={p.titulo}>
                {p.opcoes.map((o) => (
                  <button key={o} type="button" role={p.varias ? "checkbox" : "radio"} className="voz"
                          aria-checked={p.varias ? (respostas[p.id] ?? "").split("; ").includes(o) : respostas[p.id] === o}
                          onClick={() => responder(p.id, p.varias ? alternarOpcao(respostas[p.id] ?? "", o) : o)}>
                    {o}{o === p.recomendacao && <small className="recomendado"> recomendado</small>}
                  </button>
                ))}
              </div>
            ) : (
              <textarea className="entrada area-texto" rows={3} value={respostas[p.id] ?? ""} aria-label={p.titulo}
                        onChange={(e) => responder(p.id, e.target.value)} />
            )}
            <p className="dica">Recomendação: {p.recomendacao}</p>
          </fieldset>
        ))}
      </div>
      {erro && <p className="erro-texto">{erro}</p>}
      <div className="acoes">
        <button className="botao" onClick={() => enviar(false)} disabled={!perguntas.length || enviando}>
          <SendHorizontal size={14} /> Enviar respostas
        </button>
        <button className="botao principal" onClick={() => enviar(true)} disabled={!perguntas.length || enviando}>
          <Check size={14} /> Aceitar todas as recomendações
        </button>
        {podeManter && (
          <button className="botao" onClick={manter} disabled={enviando}
                  title="Aprova o resultado de agora sem responder: nada roda de novo e a etapa seguinte é liberada">
            <Check size={14} /> Manter como está e aprovar
          </button>
        )}
      </div>
      {podeManter && (
        <p className="dica">Responder (ou aceitar as recomendações) roda a etapa de novo com a resposta. Para não mexer em nada,
          use "Manter como está e aprovar".</p>
      )}
    </>
  );
}
