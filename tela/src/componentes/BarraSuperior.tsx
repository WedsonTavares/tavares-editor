import { AudioLines, CloudDownload, Cpu, KeyRound, ListOrdered, MessageCircleQuestion, Package, Power, Users } from "lucide-react";
import { useEffect, useState } from "react";
import { api, type NovidadesDoPainel, type Perfil, type PerguntaPendente, type SituacaoDaFila } from "../api/cliente";
import { useAoVivo } from "../aoVivo";
import { Avatar, Marca } from "./Basicos";
import { ContasDoClaude } from "./Contas";
import { Atualizar } from "./Atualizar";
import { Programas } from "./Programas";

/** Situação do VoiceStudio, conferida a cada 30 s. */
function useVoiceStudio() {
  const [pronto, setPronto] = useState<boolean | null>(null);
  useEffect(() => {
    const conferir = () => api.GET("/api/vozes").then(({ response }) => setPronto(response.ok)).catch(() => setPronto(false));
    conferir();
    const id = window.setInterval(conferir, 30000);
    return () => window.clearInterval(id);
  }, []);
  return pronto;
}

/** Perguntas do Claude esperando resposta neste perfil. */
function usePerguntasPendentes(perfilId: number) {
  const [pendentes, setPendentes] = useState<PerguntaPendente[]>([]);
  const carregar = () => api.GET("/api/perguntas-pendentes", { params: { query: { perfil_id: perfilId } } }).then(({ data }) => setPendentes(data ?? []));
  useEffect(() => { carregar(); }, [perfilId]); // eslint-disable-line react-hooks/exhaustive-deps
  useAoVivo(["pergunta", "etapa"], () => { carregar(); });
  return pendentes;
}

type Props = { perfil: Perfil; fila: SituacaoDaFila | null; aoTrocarPerfil: () => void; aoFechar: () => void };

function resumoDaFila(fila: SituacaoDaFila) {
  const rodando = fila.itens.filter((i) => i.estado === "rodando").length;
  const esperando = fila.itens.filter((i) => i.estado === "na_fila").length;
  if (!rodando && !esperando) return "Fila vazia";
  const partes = [rodando && "1 rodando", esperando && `${esperando} na fila`].filter(Boolean).join(", ");
  return fila.pausada ? `Fila pausada: ${partes}` : partes;
}

export function BarraSuperior({ perfil, fila, aoTrocarPerfil, aoFechar }: Props) {
  const voicestudio = useVoiceStudio();
  const perguntas = usePerguntasPendentes(perfil.id);
  const [contas, setContas] = useState(false);
  const [programas, setProgramas] = useState(false);
  const [atualizar, setAtualizar] = useState(false);
  const [novidades, setNovidades] = useState<NovidadesDoPainel | null>(null);
  const procurar = async () => {
    setNovidades(null);
    const { data } = await api.GET("/api/atualizacao");
    setNovidades(data ?? null);
  };
  useEffect(() => { procurar(); }, []);  // uma vez ao abrir: o botão avisa quando há versão nova
  return (
    <header className="barra">
      <Marca />
      <div className="espaco" />
      {voicestudio !== null && (
        <span className={voicestudio ? "situacao ok" : "situacao aviso"}
              title={voicestudio ? "VoiceStudio respondendo" : 'Abra o VoiceStudio e espere aparecer "Motor pronto".'}>
          <AudioLines size={14} /> {voicestudio ? "VoiceStudio pronto" : "VoiceStudio fechado"}
        </span>
      )}
      {perguntas.length > 0 && (
        <span className="situacao aviso" title={perguntas.map((p) => `${p.etapa}: ${p.video} (${p.canal})`).join("\n")}>
          <MessageCircleQuestion size={14} /> {perguntas.length === 1 ? "1 pergunta esperando" : `${perguntas.length} perguntas esperando`}
        </span>
      )}
      {fila && (() => {
        const placa = fila.itens.find((i) => i.estado === "rodando" && (i.trabalho === "voz" || i.trabalho === "render"));
        return <span className={placa ? "situacao ok" : "situacao"} title={placa ? `${placa.etapa} de ${placa.video} (${placa.perfil})` : "Nenhuma narração ou montagem rodando"}>
          <Cpu size={14} /> {placa ? `Placa em uso: ${placa.etapa}` : "Placa livre"}</span>;
      })()}
      {fila && <span className={fila.pausada && fila.itens.some((i) => i.estado === "na_fila") ? "situacao aviso" : "situacao"}><ListOrdered size={14} /> {resumoDaFila(fila)}</span>}
      <div className="perfil-chip" title={perfil.pasta_estudio}>
        <Avatar nome={perfil.nome} />
        {perfil.nome}
      </div>
      <button className={novidades?.disponivel ? "botao principal" : "botao"} onClick={() => setAtualizar(true)}
              title={novidades?.disponivel ? "Há versão nova do painel no GitHub" : "Procurar versão nova do painel"}>
        <CloudDownload size={14} /> {novidades?.disponivel ? `Atualizar (${novidades.commits.length})` : "Atualizar"}
      </button>
      <button className="botao" onClick={() => setProgramas(true)}><Package size={14} /> Programas</button>
      <button className="botao" onClick={() => setContas(true)}><KeyRound size={14} /> Contas do Claude</button>
      <button className="botao" onClick={aoTrocarPerfil}><Users size={14} /> Trocar perfil</button>
      <button className="botao perigo" onClick={aoFechar}><Power size={14} /> Fechar painel</button>
      {contas && <ContasDoClaude perfil={perfil} aoFechar={() => setContas(false)} />}
      {programas && <Programas aoFechar={() => setProgramas(false)} />}
      {atualizar && <Atualizar novidades={novidades} aoProcurar={procurar} aoFechar={() => setAtualizar(false)}
                               aoFecharPainel={() => { setAtualizar(false); aoFechar(); }} />}
    </header>
  );
}
