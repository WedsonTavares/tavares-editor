import { Check } from "lucide-react";
import { useEffect, useState } from "react";
import { api, mensagemDeErro, type Pergunta } from "../api/cliente";
import { Janela } from "./Basicos";

/** Com "varias", cada clique liga ou desliga a opção; a resposta vai como "A; B". */
function alternarOpcao(atual: string, opcao: string) {
  const escolhidas = atual ? atual.split("; ") : [];
  return (escolhidas.includes(opcao) ? escolhidas.filter((x) => x !== opcao) : [...escolhidas, opcao]).join("; ");
}

/** As perguntas do Claude no formato das rodadas: pergunta, opções e a recomendação já marcada. */
export function ResponderPerguntas({ etapa, aoFechar }: { etapa: { id: number; nome: string }; aoFechar: () => void }) {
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
