import { Flame, LoaderCircle } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api, mensagemDeErro, type Canal, type EstadoDaBusca, type Pauta } from "../api/cliente";
import { useAoVivo } from "../aoVivo";

function dia(data: string) {
  const [, m, d] = data.slice(0, 10).split("-");
  return `${d}/${m}`;
}

/** Tarefa 84: o botão "Busca do dia", ao lado do nome do canal. Traz o que está quente nas últimas 48 horas no nicho, em
 *  até 3 pautas para aprovar; o lote de 15 e as pautas que já esperam continuam como estão. Só roda no clique. */
export function BuscaDoDia({ canal, aoTerminar }: { canal: Canal; aoTerminar: () => void }) {
  const [estado, setEstado] = useState<EstadoDaBusca | null>(null);
  const [erro, setErro] = useState("");
  const carregar = useCallback(async () => {
    const { data } = await api.GET("/api/canais/{canal_id}/busca-do-dia", { params: { path: { canal_id: canal.id } } });
    setEstado(data ?? null);
  }, [canal.id]);
  useEffect(() => { setErro(""); setEstado(null); carregar(); }, [carregar]);
  useAoVivo(["busca_do_dia"], (e) => {
    if (e.dados.canal_id !== canal.id) return;
    if (e.dados.rodando) setEstado((atual) => ({ ...(atual ?? { rodando: true }), rodando: true, andamento: e.dados.andamento as string }));
    else { carregar(); aoTerminar(); }
  });

  const buscar = async () => {
    setErro("");
    const { data, error } = await api.POST("/api/canais/{canal_id}/busca-do-dia", { params: { path: { canal_id: canal.id } } });
    if (error || !data) setErro(mensagemDeErro(error));
    else setEstado(data);
  };

  const ultima = estado?.ultima;
  return (
    <>
      <button className="botao busca-do-dia" onClick={buscar} disabled={estado?.rodando}
              title="Busca no YouTube o que está quente agora no nicho (as últimas 48 horas), pesquisa os assuntos e traz até 3 pautas para aprovar">
        {estado?.rodando ? <LoaderCircle size={14} className="girando" /> : <Flame size={14} />} Busca do dia
      </button>
      <div className="busca-do-dia-estado">
        {erro && <p className="erro-texto">{erro}</p>}
        {estado?.rodando && <p className="dica">{estado.andamento}</p>}
        {!estado?.rodando && ultima && (
          ultima.erro ? <p className="erro-texto">Busca do dia de {dia(ultima.quando)}: {ultima.erro}</p> : (
            <p className="dica">
              Busca do dia de {dia(ultima.quando)} às {ultima.quando.slice(11, 16)}:{" "}
              {(ultima.entraram ?? 0) > 0 ? `${ultima.entraram} pauta${(ultima.entraram ?? 0) > 1 ? "s" : ""} em "Pautas para aprovar".`
                : ultima.motivo ? `nenhum assunto serviu (${ultima.motivo}).` : "nenhuma pauta nova."}
              {(ultima.repetidas ?? []).length > 0 && ` Ficaram de fora por repetir o que o canal já tem: ${(ultima.repetidas ?? []).join("; ")}.`}
              {(ultima.sem_fonte ?? []).length > 0 && ` Ficaram de fora sem fonte: ${(ultima.sem_fonte ?? []).join("; ")}.`}
              {(ultima.avisos ?? []).map((a) => ` ${a}`)}
            </p>
          )
        )}
      </div>
    </>
  );
}

/** O selo da pauta que veio da busca do dia: a data, até quando vale e por que está quente agora. */
export function SeloDoDia({ p }: { p: Pauta }) {
  if (!p.do_dia) return null;
  return (
    <>
      <span className="selo-do-dia">
        <Flame size={12} /> do dia {dia(p.do_dia)}{p.vale_ate ? ` · vale até ${dia(p.vale_ate)}` : ""}
      </span>
      {p.por_que_agora && <span className="dica">Por que agora: {p.por_que_agora}</span>}
    </>
  );
}
