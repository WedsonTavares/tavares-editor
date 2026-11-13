import { AudioLines, CloudDownload, Cpu, KeyRound, ListOrdered, MessageCircleQuestion, Minus, Package, Plus, Power, Settings, UserRound, Youtube } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api, type NovidadesDoPainel, type Perfil, type PerguntaPendente, type SituacaoDaFila } from "../api/cliente";
import { useAoVivo } from "../aoVivo";
import { ESCALAS } from "../layout";
import { Atualizar } from "./Atualizar";
import { Avatar, Marca } from "./Basicos";
import { ChaveDoYouTube } from "./ChaveDoYouTube";
import { ContasDoClaude } from "./Contas";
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

function resumoDaFila(fila: SituacaoDaFila) {
  const rodando = fila.itens.filter((i) => i.estado === "rodando").length;
  const esperando = fila.itens.filter((i) => i.estado === "na_fila").length;
  if (!rodando && !esperando) return "Fila vazia";
  const partes = [rodando && "1 rodando", esperando && `${esperando} na fila`].filter(Boolean).join(", ");
  return fila.pausada ? `Fila pausada: ${partes}` : partes;
}

type Janela = "atualizar" | "programas" | "contas" | "youtube" | null;
type Props = {
  perfil: Perfil; fila: SituacaoDaFila | null; escala: number; aoMudarEscala: (e: number) => void;
  aoTrocarPerfil: () => void; aoFechar: () => void; aoAbrirVideo: (canalId: number, videoId: number | null) => void;
  aoFecharDeVez: () => void;  // depois de aplicar a atualização: a fila já está pausada, não precisa perguntar de novo
  aoReabrir: () => Promise<string | null>;  // 13/11: depois de aplicar a atualização, o painel abre de novo sozinho
};

/** Menu de Configurações: o que não se usa toda hora sai da barra e fica aqui. */
function Configuracoes({ novidades, escala, aoMudarEscala, aoAbrir, aoTrocarPerfil }: {
  novidades: NovidadesDoPainel | null; escala: number; aoMudarEscala: (e: number) => void;
  aoAbrir: (j: Janela) => void; aoTrocarPerfil: () => void;
}) {
  const [aberto, setAberto] = useState(false);
  const caixa = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!aberto) return;
    const fora = (e: MouseEvent) => { if (!caixa.current?.contains(e.target as Node)) setAberto(false); };
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") setAberto(false); };
    window.addEventListener("mousedown", fora);
    window.addEventListener("keydown", esc);
    return () => { window.removeEventListener("mousedown", fora); window.removeEventListener("keydown", esc); };
  }, [aberto]);
  const abrir = (j: Janela) => { setAberto(false); aoAbrir(j); };
  const i = ESCALAS.indexOf(escala);
  const novas = novidades?.disponivel ? novidades.commits.length : 0;

  return (
    <div className="menu-caixa" ref={caixa}>
      <button className="botao" aria-haspopup="menu" aria-expanded={aberto} onClick={() => setAberto((a) => !a)}>
        <Settings size={15} /> Configurações{novas > 0 && <span className="ponto" aria-label="Há versão nova" />}
      </button>
      {aberto && (
        <div className="menu" role="menu">
          <button role="menuitem" onClick={() => abrir("atualizar")}>
            <CloudDownload size={15} /> Atualizar o painel{novas > 0 && <strong className="selo-novo">{novas} {novas === 1 ? "novidade" : "novidades"}</strong>}
          </button>
          <button role="menuitem" onClick={() => abrir("programas")}><Package size={15} /> Programas</button>
          <button role="menuitem" onClick={() => abrir("contas")}><KeyRound size={15} /> Contas do Claude</button>
          <button role="menuitem" onClick={() => abrir("youtube")}><Youtube size={15} /> Chave e cota do YouTube</button>
          <div className="menu-linha" role="group" aria-label="Tamanho da tela">
            <span>Tamanho da tela</span>
            <button className="botao icone mini" title="Menor" disabled={i <= 0} onClick={() => aoMudarEscala(ESCALAS[Math.max(0, i - 1)])}><Minus size={13} /></button>
            <button className="botao mini-texto numeros escala" title="Voltar a 100%" onClick={() => aoMudarEscala(1)}>{Math.round(escala * 100)}%</button>
            <button className="botao icone mini" title="Maior" disabled={i >= ESCALAS.length - 1} onClick={() => aoMudarEscala(ESCALAS[Math.min(ESCALAS.length - 1, i + 1)])}><Plus size={13} /></button>
          </div>
          <hr />
          <button role="menuitem" onClick={() => { setAberto(false); aoTrocarPerfil(); }}><UserRound size={15} /> Trocar perfil</button>
        </div>
      )}
    </div>
  );
}

export function BarraSuperior({ perfil, fila, escala, aoMudarEscala, aoTrocarPerfil, aoFechar, aoAbrirVideo, aoFecharDeVez, aoReabrir }: Props) {
  const voicestudio = useVoiceStudio();
  const perguntas = usePerguntasPendentes(perfil.id);
  const [janela, setJanela] = useState<Janela>(null);
  const [novidades, setNovidades] = useState<NovidadesDoPainel | null>(null);
  const procurar = async () => {
    setNovidades(null);
    const { data } = await api.GET("/api/atualizacao");
    setNovidades(data ?? null);
  };
  useEffect(() => { procurar(); }, []);  // uma vez ao abrir: Configurações avisa quando há versão nova
  const placa = fila?.itens.find((i) => i.estado === "rodando" && (i.trabalho === "voz" || i.trabalho === "render"));

  return (
    <header className="barra">
      <Marca nome={perfil.nome} dica={`Perfil em uso. Estúdio em ${perfil.pasta_estudio}. Trocar perfil fica em Configurações.`} />
      <div className="situacoes">
        {voicestudio !== null && (
          <span className={voicestudio ? "situacao ok" : "situacao aviso"}
                title={voicestudio ? "VoiceStudio respondendo" : 'Abra o VoiceStudio e espere aparecer "Motor pronto".'}>
            <AudioLines size={14} /> <span className="texto">{voicestudio ? "VoiceStudio pronto" : "VoiceStudio fechado"}</span>
          </span>
        )}
        {perguntas.length > 0 && (
          <button className="situacao aviso clicavel" onClick={() => aoAbrirVideo(perguntas[0].canal_id, perguntas[0].video_id)}
                  title={`Abre a Conversa do vídeo para responder.\n${perguntas.map((p) => `${p.etapa}: ${p.video} (${p.canal})`).join("\n")}`}>
            <MessageCircleQuestion size={14} /> <span className="texto">{perguntas.length === 1 ? "1 pergunta esperando" : `${perguntas.length} perguntas esperando`}</span>
          </button>
        )}
        {fila && (
          <span className={placa ? "situacao ok" : "situacao"} title={placa ? `${placa.etapa} de ${placa.video} (${placa.perfil})` : "Nenhuma narração ou montagem rodando"}>
            <Cpu size={14} /> <span className="texto">{placa ? `Placa em uso: ${placa.etapa}` : "Placa livre"}</span>
          </span>
        )}
        {fila && (
          <span className={fila.pausada && fila.itens.some((i) => i.estado === "na_fila") ? "situacao aviso" : "situacao"} title={resumoDaFila(fila)}>
            <ListOrdered size={14} /> <span className="texto">{resumoDaFila(fila)}</span>
          </span>
        )}
      </div>
      <div className="espaco" />
      {novidades?.disponivel && (
        <button className="botao principal" onClick={() => setJanela("atualizar")} title="Há versão nova do painel no GitHub">
          <CloudDownload size={14} /> Atualizar ({novidades.commits.length})
        </button>
      )}
      <span className="perfil-chip" title={`${perfil.nome} · estúdio em ${perfil.pasta_estudio}`}><Avatar nome={perfil.nome} /></span>
      <Configuracoes novidades={novidades} escala={escala} aoMudarEscala={aoMudarEscala} aoAbrir={setJanela} aoTrocarPerfil={aoTrocarPerfil} />
      <button className="botao perigo" onClick={aoFechar} title="Fecha o painel e desliga o servidor"><Power size={14} /> Fechar</button>
      {janela === "contas" && <ContasDoClaude perfil={perfil} aoFechar={() => setJanela(null)} />}
      {janela === "programas" && <Programas aoFechar={() => setJanela(null)} />}
      {janela === "youtube" && <ChaveDoYouTube perfilId={perfil.id} aoFechar={() => setJanela(null)} />}
      {janela === "atualizar" && <Atualizar novidades={novidades} aoProcurar={procurar} aoFechar={() => setJanela(null)}
                                            aoFecharPainel={() => { setJanela(null); aoFecharDeVez(); }} aoReabrir={aoReabrir} />}
    </header>
  );
}
